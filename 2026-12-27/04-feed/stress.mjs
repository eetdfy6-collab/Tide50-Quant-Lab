/* Offline only. Synthetic time, requests, and failures; no app state or exchange keys. */
import assert from 'node:assert/strict';
import {M,H,SPAN,pairs,create} from './updated/engine.mjs';
import {observe} from './updated/market.mjs';
const symbol=s=>s.slice(0,3)+'-USDT-SWAP';
const price=s=>s===pairs[0]?49555.5:1625;
const first=Date.parse('2026-12-26T16:03:15+08:00');
const make=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
let t,cycle,mode,seq,req,nextOpen;
Date.now=()=>t;
globalThis.fetch=async(url,init)=>{
 const k=url.pathname.split('/').at(-1),s=pairs.find(s=>symbol(s)===url.searchParams.get('instId'));
 const mid=String(price(s)),ts=String(t-170),row={instId:symbol(s),instType:'SWAP',ts,markPx:mid,last:mid,px:mid,side:'sell',sz:'1'};
 assert(s&&init.method==='GET'&&url.origin==='https://www.okx.com');
 const valid=x=>Response.json({code:'0',data:[x]});
 if(k==='mark-price')return valid(row);
 if(k==='mark-price-candles')return valid([String(Math.floor(t/M)*M-M),mid,mid,mid,mid,'1']);
 const lane={'ticker':0,'trades':1,'history-trades':2}[k];
 assert(lane!==undefined&&t>=nextOpen[k],k);
 req.push([s,k]);
 switch(mode){
  case 'normal':break;
  case 'limited':
   if(lane===0){
    nextOpen[k]=t+150000;
    return new Response(null,{status:429,headers:{'Retry-After':'150'}});
   }break;
  case 'stale':
   if(lane<2)row.ts=String(t-30000);break;
  case 'blackout':
   if(cycle<40){row.ts=String(t-31000)}break;
  case 'random':
   seq=(Math.imul(1664525,seq)+1013904223)>>>0;
   if(seq%11===0)return new Response('not json');
   if(seq%7===0)return Response.json({code:'50011',data:[]});
   if(seq%13===0)row.instId='BAD';
   if(seq%23===0)row.last='-1';
   if(seq%29===0)row.ts=String(t+1000);
   break;
  case 'delayed':
   if(s===pairs[0])row.ts=String(t-29990);
   if(s===pairs[1]){await new Promise(resolve=>setTimeout(resolve,1));t+=50;}
   break;
 }
 return valid(row);
};
for(mode of ['normal','limited','stale','blackout','random','delayed']){
 let d=create(first-H);d.count=1;
 const two=['normal','random','delayed'].includes(mode);
 d.positions=two?make(s=>({})): {[pairs[0]]:{}};
 let firstGood=null,bytes=0;nextOpen={ticker:0,trades:0,'history-trades':0};seq=121797;
 const length=mode==='delayed'?1:mode==='random'?1440:120;
 for(cycle=0;cycle<length;cycle++){
  req=[];t=first+cycle*M;const bar=Math.floor(t/SPAN)*SPAN;
  const cache={readyBar:bar,inds:make(s=>({bar,code:{}})),hour:Math.floor(t/H)*H,fundNext:t+H};
  const o=await observe(d,cache);
  assert(req.length<=3*(two?2:1));
  assert(new Set(req.map(r=>r.join('/'))).size===req.length);
  for(const s of pairs){
   const v=d.feed.symbols[s],q=o.quotes[s];
   if(!d.positions[s]){assert(!v&&q.trade===null);continue}
   assert(v.valid+v.missed===v.needed&&v.needed===cycle+1);
   assert(v.valid===v.trades+v.history+v.ticker);
   if(q.trade){
    firstGood??=cycle;
    assert(q.trade===price(s)&&q.tradeTs<=o.t&&o.t-q.tradeTs<30000);
   }else assert(!o.allow&&o.warning&&v.last.source===null);
   if(mode==='limited')assert(q.source==='trades');
   if(mode==='stale')assert(q.source==='history');
   if(mode==='normal')assert(q.source==='ticker');
   if(mode==='blackout'&&cycle<40)assert(!q.trade);
   if(mode==='delayed'&&s===pairs[0])assert(!q.trade&&v.errors.stale===1);
  }
  d.feed=JSON.parse(JSON.stringify(d.feed));
  bytes=Math.max(bytes,JSON.stringify(d.feed).length);
 }
 const st=d.feed.symbols[pairs[0]];
 if(mode==='blackout')assert(firstGood>=40&&firstGood<51&&st.last.source==='ticker');
 assert(bytes<4500);
 console.log('PASS simulated',mode,'cycles',length,'BTC valid',st.valid,'BTC missing',st.missed,'attempts',st.attempts,'max diagnostics',bytes);
}
