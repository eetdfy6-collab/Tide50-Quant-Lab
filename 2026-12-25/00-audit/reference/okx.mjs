import {SPAN,UNTIL} from './rules.mjs';
// Only public OKX SWAP data. No accounts or private endpoints.
import {pairs,tracked,LEVERAGE,ok,signals,W,H,advance,settle,DAY,event} from './engine.mjs';
const paths=['public/instruments','market/mark-price-candles','public/mark-price','public/funding-rate-history','market/candles','market/history-candles'];
const id=s=>s.slice(0,-4)+'-USDT-SWAP';
const num=v=>{ok(v!=null&&v!==''&&Number.isFinite(+v),'OKX 数据格式异常');return +v};
const pos=v=>{ok(num(v)>0,'OKX 价格或数量异常');return +v};
const units=(a,b)=>Number((pos(a)*pos(b)).toPrecision(13));
const allFor=list=>async f=>Object.fromEntries(await Promise.all(list.map(async s=>[s,await f(s)])));
async function read(path,s,args={},timeout=8500){
 ok(paths.includes(path)&&[...pairs,'BNBUSDT','SOLUSDT','XRPUSDT'].includes(s));
 const url=new URL('https://www.okx.com/api/v5/'+path);
 url.search=new URLSearchParams({instId:id(s),...args});
 const res=await fetch(url,{method:'GET',cache:'no-store',redirect:'manual',signal:AbortSignal.timeout(timeout)});
 if(!res.ok){
  const err=Error('OKX '+path+' HTTP '+res.status);
  const value=res.headers.get('Retry-After');
  if(value)err.retryAt=/^\d+$/.test(value)?Date.now()+1000*Number(value):Date.parse(value);
  err.limited=res.status===429;
  await res.body?.cancel().catch(()=>{});
  throw err;
 }
 const a=await res.json();
 if(String(a.code)==='50011')throw Object.assign(Error('OKX '+path+' 50011'),{limited:true});
 ok(a.code==='0'&&Array.isArray(a.data)&&a.data.length,'OKX '+path+' 未返回有效数据 '+s);
 if(!path.startsWith('market/'))ok(a.data.every(v=>v.instId===id(s)&&v.instType==='SWAP'),'合约标识异常');
 return a.data;
}
async function rule(s){
 const [v]=await read(paths[0],s,{instType:'SWAP'});
 ok(v.state==='live'&&v.ctType==='linear'&&v.ctValCcy===s.slice(0,-4)&&v.settleCcy==='USDT'&&pos(v.lever)>=30,'合约状态异常 '+s);
 const unit=units(v.ctVal,v.ctMult||1);
 return {maxLever:pos(v.lever),step:units(v.lotSz,unit),tick:pos(v.tickSz),minqty:units(v.minSz,unit),maxqty:units(v.maxMktSz,unit),minimum:0};
}
async function quarter(s,end,volume,key='recent',timeout=8500){
 const n=volume?21:32;
 const raw=await read(paths[volume?(key==='history'?5:4):1],s,{bar:'15m',after:String(end),limit:String(n)},timeout);
 ok(raw.length===n,'15分钟数据不足 '+s);
 return raw.slice().reverse().map((r,i)=>{
  const t=pos(r[0]);
  ok(t===end-(n-i)*SPAN&&r.at(-1)==='1','15分钟线未收完或缺失 '+s);
  if(volume){ok(r.length===9&&typeof r[5]==='string'&&r[5].trim()!=='','成交张数格式异常');const v=num(r[5]);ok(v>=0);return [t,v]}
  const [o,h,l,c]=r.slice(1,5).map(pos);
  ok(h>=Math.max(o,c)&&l<=Math.min(o,c),'标记价范围异常');
  return [t,o,h,l,c];
 });
}
async function bars(s,bar,old){
 let end=bar, out=[];
 const prev=old?.at(-1)?.[0]+H;
 for(let n=0;n<4&&out.length<W;n++){
  if(prev===end){out=old.concat(out);break}
  const want=Math.min(100,W-out.length,prev<end?(end-prev)/H:W);
  const raw=await read(paths[1],s,{bar:'1H',after:String(end),limit:String(want)});
  const rows=raw.slice().reverse().map((r,i)=>{
   const [t,o,h,l,c]=r.slice(0,5).map(pos);
   ok(t===end-(raw.length-i)*H&&r[5]==='1'&&h>=Math.max(o,c)&&l<=Math.min(o,c),'OKX 小时线未收完或缺失 '+s);
   return [t,o,h,l,c];
  });
  end=rows[0][0];out=rows.concat(out);
 }
 out=out.slice(-W);
 ok(out.length===W&&out[0][0]===bar-W*H&&out.at(-1)[0]===bar-H,'OKX 小时线不足 '+s);
 return out;
}
// Both routes are public OKX trade candles for the very same SWAP contract.
// Each route has its own backoff. Explicit Retry-After also pauses the batch.
function volumeState(now,stats){
 const lane=()=>({requests:0,valid:0,limited:0,errors:0,until:0,streak:0});
 return {since:now,baseline:{...stats},history:lane(),recent:lane(),fallback:0,
  candidates:0,valid:0,expired:0,blocked:0,late:0,lagSum:0,maxLag:0,events:[],probe:{attempts:0}};
}
function logVolume(v,row){v.events.unshift(row);v.events.length=Math.min(60,v.events.length)}
function backoff(v,key,err){
 const lane=v[key],now=Date.now();
 if(err.limited)lane.limited++;else lane.errors++;
 lane.streak=Math.min(4,lane.streak+1);
 const retry=Number.isFinite(err.retryAt)?err.retryAt:0;
 lane.until=Math.max(retry,now+(err.limited?45000:15000)*2**(lane.streak-1));
 if(retry>now)v.pauseUntil=Math.max(v.pauseUntil||0,retry);
}
function success(lane,closed){
 lane.streak=0;lane.until=0;lane.valid++;lane.lastValid=closed;
}
async function probeHistory(v,closed){
 const test=v.probe,lane=v.history,now=Date.now();
 if(test.ok||test.attempts>=3||lane.valid||now<lane.until||now<v.pauseUntil||now<test.after||now-closed<300000||now-closed>SPAN-30000)return;
 test.attempts++;test.t=now;test.after=now+60000;
 try{
  const rows=await quarter('BTCUSDT',closed,true,'history',2400);
  test.ok=true;test.closed=closed;test.bars=rows.length;test.error='';
  lane.streak=0;lane.until=0;
 }catch(e){
  test.error=String(e.message).slice(0,80);
  // Diagnostic counts never enter candidate, request or success rates.
  const tmp={history:{...lane}};
  backoff(tmp,'history',e);
  lane.until=tmp.history.until;lane.streak=tmp.history.streak;
  if(tmp.pauseUntil)v.pauseUntil=tmp.pauseUntil;
 }
}
async function loadSignals(d,cache,closed,stats,v){
 const same=cache.signalEnd===closed&&cache.revision===4;
 const inds=same?{...cache.inds}:{};
 const pending=same?{...cache.pending}:{};
 const pricesMissing=[];
 const deadline=closed+300000;
 const budget=Math.min(Date.now()+8500,deadline);
 const preSwitch=closed<=Math.max(d.switchAt||0,v.since);
 if(!same&&cache.revision===4){
  for(const s of Object.keys(cache.pending||{})){
   stats.expired++;v.expired++;logVolume(v,{s,bar:cache.signalEnd,state:'expired'});
  }
 }
 await Promise.all(pairs.map(async s=>{
  if(inds[s])return;
  try{
   const rows=await quarter(s,closed,false);
   const info=signals(rows,cache.history[s],null);
   inds[s]=info;
   if(preSwitch){
    if(info.needsVolume)inds[s]={...info,reason:'等待新收盘',needsVolume:false};
   }else if(info.needsVolume){
    pending[s]={rows,tries:0};stats.candidates++;v.candidates++;
   }else stats.skipped++;
  }catch(e){pricesMissing.push(s+' '+String(e.message).slice(0,65))}
 }));
 let previousRequest=null;
 const queued=Object.keys(pending).sort((a,b)=>pending[a].tries-pending[b].tries||pairs.indexOf(a)-pairs.indexOf(b));
 function expire(s){
  inds[s]={...inds[s],reason:'信号已过期',needsVolume:false};
  delete pending[s];stats.expired++;v.expired++;
  logVolume(v,{s,bar:closed,state:'expired'});
 }
 for(const s of queued){
  const rec=pending[s];
  if(Date.now()>=deadline){expire(s);continue}
  for(const key of ['history','recent']){
   const lane=v[key];
   if(Date.now()>=budget||Date.now()<v.pauseUntil)break;
   if(Date.now()<lane.until)continue;
   if(previousRequest!==null){
    const wait=350-(Date.now()-previousRequest);
    if(wait>0)await new Promise(resolve=>setTimeout(resolve,wait));
   }
   const remaining=budget-Date.now();
   if(remaining<400)break;
   previousRequest=Date.now();
   stats.requests++;lane.requests++;if(pending[s].tries)stats.retries++;
   pending[s]={...pending[s],tries:pending[s].tries+1};
   try{
    const vol=await quarter(s,closed,true,key,Math.min(2500,remaining));
    if(Date.now()>=deadline){expire(s);break}
    const info=signals(rec.rows,cache.history[s],vol);
    ok(info.volumeRatio!=null,'成交量中位数无效');
    success(lane,closed);
    if(key==='recent')v.fallback++;
    inds[s]=info;delete pending[s];
    stats.valid++;stats.lastValid=closed;
    const lag=Date.now()-closed;
    v.valid++;v.lagSum+=lag;v.maxLag=Math.max(lag,v.maxLag);
    if(lag>=60000)v.late++;
    if(!info.side)v.blocked++;
    logVolume(v,{s,bar:closed,key,lag,ratio:info.volumeRatio,state:info.side?'confirmed':'low',trend:info.trend,entry:info.entryType});
    break;
   }catch(e){
    backoff(v,key,e);
    if(e.limited)stats.limited++;
    pending[s].error=String(e.message).slice(0,70);
   }
  }
  if(pending[s]&&Date.now()>=deadline)expire(s);
 }
 const waiting=Object.keys(pending);
 const missed=Object.values(inds).some(i=>i.reason==='信号已过期');
 const ready=!pricesMissing.length&&!waiting.length;
 const warning=pricesMissing.join(' / ')||(waiting.length?'等待补量 '+waiting.join(' ')+' '+(pending[waiting[0]].error||''):missed?'成交量未及时获取，候选已过期':'');
 const updated={...cache,revision:4,inds,pending,signalEnd:closed,full:ready,missed};
 return {updated,warning:warning?'部分信号暂停 · '+warning.slice(0,200):''};
}
export async function refresh(d,cache){
 const now=Date.now(),bar=Math.floor(now/H)*H;
 const watch=tracked(d),all=allFor(watch);
 if(cache?.universe!==watch.join())cache=null;
 const closed=Math.floor(now/SPAN)*SPAN;
 let warning='',inds=null,canEnter=true;
 try{
  if(cache?.bar!==bar){
   const rules=await all(rule);
   const history=await all(s=>bars(s,bar,cache?.history[s]));
   cache={universe:watch.join(),bar,rules,history,revision:cache?.revision,pending:cache?.pending,signalEnd:cache?.signalEnd,throttle:cache?.throttle};
  }
  const stats=d.volumeStats??={since:now,requests:0,skipped:0,candidates:0,valid:0,retries:0,limited:0,expired:0};
  const v=d.volume23??=volumeState(now,stats);
  if(cache.throttle?.until>now)v.pauseUntil=Math.max(v.pauseUntil||0,cache.throttle.until);
  if(cache.revision!==4||cache.signalEnd!==closed||!cache.full){
   const batch=await loadSignals(d,cache,closed,stats,v);
   cache=batch.updated;
   warning=batch.warning;
  }
  if(d.cloudCount&&cache.full&&!cache.missed&&!warning)await probeHistory(v,closed);
  inds=cache.inds;
 }catch(e){
  if(!cache||!d.switchAt)throw e;
  warning='暂停新仓 · '+String(e.message).slice(0,100);
 }
 if(now>=d.next_fund&&cache.bar===bar){
  try{
   const results=await all(async s=>{
    const rates=await read(paths[3],s,{limit:'100'});
    return rates.map(v=>[pos(v.fundingTime),num(v.realizedRate)]).sort((a,b)=>a[0]-b[0]);
   });
   for(const s of watch){
    for(const [t,rate] of results[s]){
     if(t>now)continue;
     if(t>d.start&&t>(d.rates[s]||0)){
      const row=cache.history[s].find(r=>r[0]+H===t);
      ok(row,'缺少资金费结算参考价');
      settle(d,s,t,rate,row[4]);
     }
     d.latest[s]={rate,t};
    }
   }
   d.next_fund=Math.min(now+900000,bar+H+30000);
  }catch(e){warning='资金费未同步，暂停新仓';ok(d.cloudCount>0,warning);canEnter=false}
 }
 const quotes=await all(async s=>{
  const [q]=await read(paths[2],s,{instType:'SWAP'});
  return {price:pos(q.markPx),ts:pos(q.ts),rate:d.latest[s].rate};
 });
 const t=Date.now();
 if(!d.cloudCount){
  d.start=t;d.last=t-1;d.end=UNTIL;d.largest=0;
  for(const a of Object.values(d.accounts))a.day=Math.floor((t+8*H)/DAY);
 }
 if(t>=closed+SPAN||Object.values(quotes).some(q=>q.ts<closed)){
  inds=null;warning='行情跨周期，暂停新仓';
 }
 if(!d.cloudCount)ok(inds&&cache.full,warning||'首次行情未就绪');
 advance(d,t,inds,quotes,cache.rules,canEnter);
 if(inds&&cache.full&&!cache.missed)d.signalClose=closed;
 for(const s of tracked(d)){
  const q=d.quotes[s];q.min=Number((cache.rules[s].minqty*q.price).toPrecision(5));
  q.ts=quotes[s].ts;q.rateTime=d.latest[s].t;q.contract=id(s);
 }
 if(warning){d.message=warning;d.issues++;event(d,t,warning)}
 return cache;
}
export function createPaper(){
 const make=kind=>({kind,cash:50,eq:50,high:50,dd:0,entries:0,locked:false,fees:0,funding:0,day:0,opening:50,brake:false,rest:0,losses:0,closed:0,wins:0,positions:{},cool:{},taken:{},ledger:[],curve:[],realized:[],status:{}});
 return {mode:'paper',venue:'OKX',leverage:LEVERAGE,margin:'cross',start:Date.now(),complete:false,count:0,cloudCount:0,accounts:{long:make('long'),short:make('short')},quotes:{},missed:0,largest:0,issues:0,gaps:[],events:[],rates:{},latest:{},next_fund:0,reason:'',message:'',pid:0};
}

