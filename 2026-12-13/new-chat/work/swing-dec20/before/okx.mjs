import {SPAN,UNTIL} from './rules.mjs';
// Only public OKX SWAP data. No accounts or private endpoints.
import {pairs,ok,signals,W,H,advance,settle,DAY,event} from './engine.mjs';
const paths=['public/instruments','market/mark-price-candles','public/mark-price','public/funding-rate-history','market/candles'];
const id=s=>s.slice(0,-4)+'-USDT-SWAP';
const num=v=>{ok(v!=null&&v!==''&&Number.isFinite(+v),'OKX 数据格式异常');return +v};
const pos=v=>{ok(num(v)>0,'OKX 价格或数量异常');return +v};
const units=(a,b)=>Number((pos(a)*pos(b)).toPrecision(13));
const all=async f=>Object.fromEntries(await Promise.all(pairs.map(async s=>[s,await f(s)])));
async function read(path,s,args={}){
 ok(paths.includes(path)&&pairs.includes(s));
 const url=new URL('https://www.okx.com/api/v5/'+path);
 url.search=new URLSearchParams({instId:id(s),...args});
 const res=await fetch(url,{method:'GET',cache:'no-store',redirect:'manual',signal:AbortSignal.timeout(path===paths[4]?3000:8500)});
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
 return {step:units(v.lotSz,unit),tick:pos(v.tickSz),minqty:units(v.minSz,unit),maxqty:units(v.maxMktSz,unit),minimum:0};
}
async function quarter(s,end,volume){
 const n=volume?21:32;
 const raw=await read(paths[volume?4:1],s,{bar:'15m',after:String(end),limit:String(n)});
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
// The price-only pass never returns an entry. Only a setup that needs
// volume can trigger a request. Each cached series belongs to one closed bar.
async function loadSignals(d,cache,closed,stats){
 const same=cache.signalEnd===closed&&cache.revision===2;
 const inds=same?{...cache.inds}:{};
 const pending=same?{...cache.pending}:{};
 const failures=[],pricesMissing=[];
 const throttle={until:0,count:0,...cache.throttle};
 const deadline=closed+300000;
 const budget=Math.min(Date.now()+8000,deadline);
 await Promise.all(pairs.map(async s=>{
  if(inds[s])return;
  try{
   const rows=await quarter(s,closed,false);
   const info=signals(rows,cache.history[s],null);
   inds[s]=info;
   if(info.needsVolume){
    pending[s]={rows,tries:0};stats.candidates++;
   }else stats.skipped++;
  }catch(e){pricesMissing.push(s+' '+String(e.message).slice(0,65))}
 }));
 let lastRequest=0;
 const queued=Object.keys(pending).sort((a,b)=>pending[a].tries-pending[b].tries||pairs.indexOf(a)-pairs.indexOf(b));
 for(const s of queued){
  const rec=pending[s];
  if(Date.now()>=deadline||closed<=d.switchAt){
   inds[s]={...inds[s],reason:closed<=d.switchAt?'等待新收盘':'信号已过期',needsVolume:false};
   delete pending[s];
   if(closed>d.switchAt)stats.expired++;
   continue;
  }
  if(Date.now()<throttle.until||Date.now()>=budget)break;
  if(lastRequest)await new Promise(resolve=>setTimeout(resolve,350));
  if(Date.now()>=budget)break;
  lastRequest=Date.now();
  stats.requests++;if(rec.tries)stats.retries++;
  pending[s]={...rec,tries:rec.tries+1};
  try{
   const vol=await quarter(s,closed,true);
   const info=signals(rec.rows,cache.history[s],vol);
   ok(info.volumeRatio!=null,'成交量中位数无效');
   inds[s]=info;delete pending[s];
   stats.valid++;stats.lastValid=closed;
   throttle.until=0;throttle.count=0;
  }catch(e){
   failures.push(s+' '+String(e.message).slice(0,65));
   if(e.limited||e.retryAt>Date.now()){
    if(e.limited)stats.limited++;
    throttle.count=Math.min(throttle.count+1,3);
    throttle.until=Math.max(Date.now()+45000*2**(throttle.count-1),Number.isFinite(e.retryAt)?e.retryAt:0);
    break;
   }
  }
 }
 const waiting=Object.keys(pending);
 const missed=Object.values(inds).some(i=>i.reason==='信号已过期');
 const ready=!pricesMissing.length&&!waiting.length;
 const warning=[...pricesMissing,...failures].join(' / ')||(waiting.length?'等待补量 '+waiting.join(' '):'');
 const updated={...cache,revision:2,inds,pending,throttle,signalEnd:closed,full:ready,missed};
 return {updated,warning:warning?'部分信号暂停 · '+warning.slice(0,200):''};
}
export async function refresh(d,cache){
 const now=Date.now(),bar=Math.floor(now/H)*H;
 const closed=Math.floor(now/SPAN)*SPAN;
 let warning='',inds=null,canEnter=true;
 try{
  if(cache?.bar!==bar){
   const rules=await all(rule);
   const history=await all(s=>bars(s,bar,cache?.history[s]));
   cache={bar,rules,history,throttle:cache?.throttle};
  }
  const stats=d.volumeStats??={since:now,requests:0,skipped:0,candidates:0,valid:0,retries:0,limited:0,expired:0};
  if(cache.revision!==2||cache.signalEnd!==closed||!cache.full){
   const batch=await loadSignals(d,cache,closed,stats);
   cache=batch.updated;
   warning=batch.warning;
  }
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
   for(const s of pairs){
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
 for(const s of pairs){
  const q=d.quotes[s];q.min=Number((cache.rules[s].minqty*q.price).toPrecision(5));
  q.ts=quotes[s].ts;q.rateTime=d.latest[s].t;q.contract=id(s);
 }
 if(warning){d.message=warning;d.issues++;event(d,t,warning)}
 return cache;
}
export function createPaper(){
 const make=kind=>({kind,cash:50,eq:50,high:50,dd:0,entries:0,locked:false,fees:0,funding:0,day:0,opening:50,brake:false,rest:0,losses:0,closed:0,wins:0,positions:{},cool:{},taken:{},ledger:[],curve:[],realized:[],status:{}});
 return {mode:'paper',venue:'OKX',leverage:30,margin:'cross',start:Date.now(),complete:false,count:0,cloudCount:0,accounts:{long:make('long'),short:make('short')},quotes:{},missed:0,largest:0,issues:0,gaps:[],events:[],rates:{},latest:{},next_fund:0,reason:'',message:'',pid:0};
}

