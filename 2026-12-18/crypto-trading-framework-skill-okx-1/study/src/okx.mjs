// Only public OKX SWAP data. No accounts or private endpoints.
import {pairs,ok,signals,W,H,advance,settle,DAY,FIVE,event} from './engine.mjs';
const paths=['public/instruments','market/mark-price-candles','public/mark-price','public/funding-rate-history'];
const id=s=>s.slice(0,-4)+'-USDT-SWAP';
const num=v=>{ok(v!=null&&v!==''&&Number.isFinite(+v),'OKX 数据格式异常');return +v};
const pos=v=>{ok(num(v)>0,'OKX 价格或数量异常');return +v};
const units=(a,b)=>Number((pos(a)*pos(b)).toPrecision(13));
const all=async f=>Object.fromEntries(await Promise.all(pairs.map(async s=>[s,await f(s)])));
async function read(path,s,args={}){
 ok(paths.includes(path)&&pairs.includes(s));
 const url=new URL('https://www.okx.com/api/v5/'+path);
 url.search=new URLSearchParams({instId:id(s),...args});
 const res=await fetch(url,{method:'GET',cache:'no-store',redirect:'manual',signal:AbortSignal.timeout(8500)});
 ok(res.ok,'OKX '+path+' HTTP '+res.status);
 const a=await res.json();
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
async function fiveBars(s,end){
 const raw=await read(paths[1],s,{bar:'5m',after:String(end),limit:'100'});
 ok(raw.length===100,'5分钟线不足 '+s);
 return raw.slice().reverse().map((r,i)=>{
  const [t,o,h,l,c]=r.slice(0,5).map(pos);
  ok(t===end-(100-i)*FIVE&&r[5]==='1'&&h>=Math.max(o,c)&&l<=Math.min(o,c),'5分钟线未收完或缺失 '+s);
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
export async function refresh(d,cache){
 const now=Date.now(),bar=Math.floor(now/H)*H;
 const closed=Math.floor(now/FIVE)*FIVE;
 let warning='',inds=null;
 try{
  if(cache?.bar!==bar){
   const rules=await all(rule);
   const history=await all(s=>bars(s,bar,cache?.history[s]));
   cache={bar,rules,history};
  }
  if(cache.fiveEnd!==closed||!cache.full){
   const next=cache.fiveEnd===closed?{...cache.inds}:{};
   const missing=[];
   for(const s of pairs){
    if(next[s])continue;
    try{next[s]=signals(await fiveBars(s,closed),cache.history[s])}
    catch(e){
     if(!d.cloudCount)throw e;
     missing.push(s+' '+String(e.message).slice(0,70));
    }
   }
   cache={...cache,inds:next,fiveEnd:closed,full:missing.length===0};
   if(missing.length)warning='部分信号暂停 · '+missing.join(' / ').slice(0,200);
  }
  // Keep the 15m cache intact across a short-strategy rollout.
  inds=Object.fromEntries(Object.entries(cache.inds).map(([s,v])=>[s,v.breakout?.model==='reclaim'?{base:v.base}:v]));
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
  }catch(e){warning='资金费未同步，暂停新仓';ok(d.cloudCount>0,warning);inds=null}
 }
 const quotes=await all(async s=>{
  const [q]=await read(paths[2],s,{instType:'SWAP'});
  return {price:pos(q.markPx),ts:pos(q.ts),rate:d.latest[s].rate};
 });
 const t=Date.now();
 if(!d.cloudCount){
  d.start=t;d.last=t-1;d.end=t+15*DAY;d.largest=0;
  for(const a of Object.values(d.accounts))a.day=Math.floor((t+8*H)/DAY);
 }
 if(t>=closed+FIVE||Object.values(quotes).some(q=>q.ts<closed)){
  inds=null;warning='行情跨周期，暂停新仓';
 }
 if(!d.cloudCount)ok(inds&&cache.full,'首次行情未就绪');
 advance(d,t,inds,quotes,cache.rules);
 if(inds&&cache.full)d.signalClose=closed;
 for(const s of pairs){
  const q=d.quotes[s];q.min=Number((cache.rules[s].minqty*q.price).toPrecision(5));
  q.ts=quotes[s].ts;q.rateTime=d.latest[s].t;q.contract=id(s);
 }
 if(warning){d.message=warning;d.issues++;event(d,t,warning)}
 return cache;
}
export function createPaper(){
 const make=kind=>({kind,cash:50,eq:50,high:50,dd:0,entries:0,locked:false,fees:0,funding:0,day:0,opening:50,brake:false,rest:0,losses:0,closed:0,wins:0,positions:{},cool:{},taken:{},ledger:[],curve:[],realized:[],status:{}});
 return {mode:'paper',venue:'OKX',leverage:30,margin:'cross',start:Date.now(),complete:false,count:0,cloudCount:0,accounts:{breakout:make('breakout'),base:make('base')},quotes:{},missed:0,largest:0,issues:0,gaps:[],events:[],rates:{},latest:{},next_fund:0,reason:'',message:'',pid:0};
}

