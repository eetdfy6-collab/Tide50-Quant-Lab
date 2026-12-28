import {pricePlan} from './signals.mjs';
import {step} from './logic.mjs';
export const M=60000,Q=M*15,H=60*M,DAY=24*H,coins=['BTC','ETH'];
const must=(x,msg)=>{if(!x)throw Error(msg)};
const url='https://www.okx.com/api/v5/';
const id=c=>c+'-USDT-SWAP';
const paths=['public/instruments','market/books','public/mark-price','market/mark-price-candles','market/history-mark-price-candles','market/candles','market/history-candles','public/funding-rate-history','market/ticker'];
async function ask(n,c,args={}){
 const u=new URL(paths[n],url);u.search=new URLSearchParams({instId:id(c),...args});
 const a=Date.now();let r;
 try{r=await fetch(u,{method:'GET',cache:'no-store',redirect:'manual',signal:AbortSignal.timeout(8500)})}
 catch(e){throw Error(c+' network '+n+' '+e.name+' '+String(e.message).slice(0,55))}
 must(r.ok,c+' HTTP '+r.status+' feed '+n);
 const result=await r.json();
 must(result.code==='0'&&result.data?.length,c+' feed '+n+' code '+String(result.code).slice(0,9));
 return {rows:result.data,ms:Date.now()-a};
}
async function series(c,end,bar,n,vol=false){
 const dt=bar==='1H'?H:bar==='15m'?Q:M;
 let err;
 for(const code of vol?[6,5]:[3,4]){
  try{
   const a=(await ask(code,c,{bar,after:String(end),limit:String(n)})).rows;
   must(a.length===n,'length');
   return a.reverse().map((z,i)=>{
    const v=z.slice(0,vol?6:5).map(Number);
    must(z.at(-1)==='1'&&v[0]===end-(n-i)*dt&&v.every(Number.isFinite)&&v[3]>0&&v[2]>=Math.max(v[1],v[4])&&v[3]<=Math.min(v[1],v[4])&&(!vol||v[5]>=0),'candle');
    return v;
   })
  }catch(e){err=e;if(/429|50011/.test(e.message))break}
 }
 throw Error(c+' '+bar+' '+err.message);
}
export function validate(b,m,t){
 const bookAgeMs=t-Number(b.ts),markAgeMs=t-Number(m.ts);
 must(Math.max(bookAgeMs,markAgeMs)<8000&&Math.min(bookAgeMs,markAgeMs)>-1500,'stale price');
 const bid=+b.bids[0][0],ask=+b.asks[0][0],mark=+m.markPx;
 must(bid>0&&ask>=bid&&mark>0&&Number.isFinite(ask+bid+mark),'crossed book');
 return {bookAgeMs,markAgeMs,bid,ask,mark,spreadBps:2e4*(ask-bid)/(ask+bid)};
}
export async function quarter(previous,t){
 const bar=t-t%Q,h=t-t%H;
 if(previous?.bar===bar)return previous;
 const cache={bar,feed:{},rules:{}};
 for(const c of coins){
  const s=c+'USDT';
  let r=previous?.rules?.[s];
  if(!r||Math.floor(previous.bar/H)!==Math.floor(h/H)){
   const a=(await ask(0,c,{instType:'SWAP'})).rows[0];
   must(a.instId===id(c)&&a.state==='live'&&a.ctValCcy===c&&a.ctType==='linear','spec');
   const unit=+a.ctVal*+a.ctMult;
   r={unit,step:unit*+a.lotSz,minqty:unit*+a.minSz,maxqty:unit*+a.maxMktSz,tick:+a.tickSz,maxLever:+a.lever};
   must(Object.values(r).every(v=>Number.isFinite(v)&&v>0),'invalid lot');
  }
  cache.rules[s]=r;
  const [hours,q]=await Promise.all([previous?.feed?.[s]?.h?.at(-1)?.[0]===h-H?previous.feed[s].h:series(c,h,'1H',100),series(c,bar,'15m',c==='ETH'?96:32)]);
  const v=pricePlan(q.slice(-32),hours).needed?await series(c,bar,'15m',21,true):[];
  cache.feed[s]={h:hours,q:q.slice(-32),v:v.map(b=>[b[0],b[5]])};
  if(c==='ETH')cache.eth=q;
 }
 return cache;
}
export async function advance(seed,cache){
 const end=cache.bar,last=end-13*Q;
 const rows=cache.eth,lows=seed.lows.filter(([u])=>u>=end-32*DAY);
 if(seed.last>=last)return seed;
 let next=seed.last+Q;
 const first=rows[0][0]+21*Q;
 if(next<first){
  // Missing a feature window after a long outage. No fabricated entries.
  next=first;seed.invalidUntil=end+32*DAY;
 }
 for(let j=next;j<=last;j+=Q){
  const k=(j-rows[0][0])/Q;
  const level=Math.min(...rows.slice(k-21,k-1).map(r=>r[3]));
  if(rows[k-1][4]>=level)continue;
  const r=await series('ETH',j+7*M,'1m',1);
  lows.push([j,+(rows[k+12][1]<r[0][1])]);
 }
 return {last,lows,invalidUntil:seed.invalidUntil||0};
}
async function depth(c){
 const start=Date.now();
 try{return await ask(1,c,{sz:'5'})}
 catch(err){
  const a=await ask(8,c),r=a.rows[0];
  must(r.instId===id(c),'ticker symbol');
  return {rows:[{ts:r.ts,bids:[[r.bidPx,r.bidSz]],asks:[[r.askPx,r.askSz]]}],ms:Date.now()-start,reason:err.message};
 }
}
export async function sample(prev,cache,seed,t,halt){
 const rates=[],feed={},rules=cache.rules,quotes={};
 const mm=await Promise.all(coins.map(c=>series(c,t,'1m',96)));
 for(const [index,c] of coins.entries()){
  const s=c+'USDT',m=mm[index];
  feed[s]={...cache.feed[s],m};
  const since=Math.min(...Object.values(prev?.accounts||{}).map(d=>d.positions[s]?.since??Infinity));
  if(since<t){
   const vals=(await ask(7,c,{limit:'20'})).rows;
   must(Math.min(...vals.map(r=>+r.fundingTime))<=since,'funding history');
   for(const v of vals.reverse()){
    const ts=Math.floor(+v.fundingTime/M)*M;
    if(ts<=since||ts>t)continue;
    const u=m.find(b=>b[0]===ts-M)||(await series(c,ts,'1m',1))[0];
    const rate=+(v.realizedRate||v.fundingRate);
    must(Number.isFinite(rate)&&Math.abs(rate)<1,'funding');
    rates.push({s,t:ts,rate,price:u[4]});
   }
  }
 }
 const books=await Promise.all(coins.map(c=>Promise.all([depth(c),ask(2,c,{instType:'SWAP'})])));
 for(const [i,c] of coins.entries()){
  const s=c+'USDT',a=feed[s],[[b],[m]]=books[i].map(k=>k.rows);
  const z=validate(b,m,Date.now());must(m.instId===id(c),'symbol');
  for(const side of ['asks','bids']){
   a[side]=b[side].map(v=>[+v[0],+v[1]*rules[s].unit]);
   must(a[side].every(([p,q])=>p>0&&q>0&&Number.isFinite(p+q)),'depth');
  }
  a.quote={trade:(z.bid+z.ask)/2,price:z.mark,askSize:a.asks[0][1],bidSize:a.bids[0][1]};
  quotes[s]={...z,levels:a.bids.length,via:books[i][0].reason?'ticker':'books',fallback:books[i][0].reason,bookMs:books[i][0].ms,markMs:books[i][1].ms};
 }
 const res=step({t,feed,rules,rates,state:prev,lows:seed.lows,halt:halt||seed.invalidUntil>t});
 return {...res,quotes};
}
