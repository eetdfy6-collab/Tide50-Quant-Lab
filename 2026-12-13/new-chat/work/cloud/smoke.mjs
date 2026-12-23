import {Miniflare} from 'miniflare';
import {readFileSync} from 'node:fs';
import {createHash,randomBytes} from 'node:crypto';
import assert from 'node:assert/strict';
import {pairs,H} from './engine.mjs';
const local=randomBytes(32).toString('base64url'),sha=createHash('sha256').update(local).digest('hex');
const seed=JSON.parse(readFileSync(process.argv[2],'utf8'));
const out=async req=>{
 const url=new URL(req.url);const symbol=url.searchParams.get('symbol');
 assert.equal(url.hostname,'fapi.binance.com');assert.equal(req.method,'GET');
 switch(url.pathname.split('/').at(-1)){
 case 'time': return Response.json({serverTime:Date.now()});
 case 'exchangeInfo':return Response.json({symbols:pairs.map(symbol=>({symbol,status:'TRADING',marginAsset:'USDT',quoteAsset:'USDT',contractType:'PERPETUAL',filters:[
 {filterType:'LOT_SIZE',stepSize:0.001,minQty:0.001,maxQty:5000},{filterType:'MARKET_LOT_SIZE',stepSize:0.001,minQty:0.001,maxQty:5000},
 {filterType:'PRICE_FILTER',tickSize:.001},{filterType:'MIN_NOTIONAL',notional:5}]}))});
 case 'markPriceKlines':return Response.json(Array.from({length:336},(_,j)=>{const t=+url.searchParams.get('startTime')+H*j;return [t,100,110,85,100,0,t+H-1]}));
 case 'premiumIndex':return Response.json({symbol,markPrice:100,lastFundingRate:0,time:Date.now()});
 case 'fundingRate':return Response.json([]);
 default:throw Error('bad route')
 }
};
const mf=new Miniflare({modules:true,scriptPath:'build/worker.js',compatibilityDate:'2025-10-01',bindings:{CONTROL_HASH:sha},durableObjects:{TIDE:{className:'Tide',useSQLite:true}},outboundService:out});
const call=async (path,body)=>{
 const r=await mf.dispatchFetch('http://localhost/'+path,{headers:{authorization:'Bearer '+local},method:body?'POST':'GET',body:body?JSON.stringify(body):undefined});
 if(!r.ok)throw Error('HTTP '+r.status+' '+await r.text());return r.json();
};
try{
 assert.equal((await mf.dispatchFetch('http://localhost/snapshot')).status,404);
 assert.equal((await call('snapshot')).state,null);
 const first=await call('start',seed);assert.equal(first.state.count,seed.count+1);
 assert.ok(first.next>Date.now());assert.equal((await call('start',seed)).state.count,first.state.count);
 console.log('local simulation: access checks, state import, repeated start, SQLite and scheduling verified');
 if(process.argv.includes('--wait')){
  await new Promise(r=>setTimeout(r,66000));
  const b=await call('snapshot');console.log('fresh samples',b.state.cloudCount,b.state.message);
  assert.ok(b.state.cloudCount>1);
 }
 const last=await call('stop',{});assert.equal(last.state.complete,true);assert.equal((await call('snapshot')).next,null);
 console.log('stop and final ledger verified');
}finally{await mf.dispose()}

