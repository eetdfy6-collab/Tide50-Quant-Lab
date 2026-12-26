import assert from 'node:assert/strict';
import fs from 'node:fs';
import {tick,create,check,pairs,H,M,SPAN} from './updated/engine.mjs';
import {observe,pricePlan} from './updated/market.mjs';
import {observe as priorObserve} from './original/market.mjs';
import {tick as priorTick} from './original/engine.mjs';
const [BTC,ETH]=pairs;
const obj=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const base=Date.parse('2026-12-26T20:00:00+08:00');
const rules=obj(s=>({maxLever:100,tick:s===BTC?.1:.01,step:s===BTC?.0001:.001,minqty:.0001,maxqty:500}));
const ref=s=>s===BTC?49000:1500;
const ind=(bar,side={})=>obj(s=>({s,bar,code:side[s]?{B:side[s]}:{},start:{B:bar},type:{B:'breakout'},edges:{B:ref(s)*(1-(side[s]||0)*.001)},trend:0,atr:ref(s)*.004,reference:ref(s),close:ref(s),v:3,er:.1,reason:'No signal'}));
function synth(){
 const d=create(base-2*H);
 const t=base+M;
 tick(d,{t,quotes:obj(s=>({ts:t,price:ref(s),trade:ref(s)})),inds:ind(base,{[ETH]:1}),rules});
 check(d);assert(d.positions[ETH]);return d;
}
const fromAccount=process.argv.includes('--copy');
const initial=fromAccount?JSON.parse(fs.readFileSync('.local/before.json')).state:synth();
check(initial);const coin=Object.keys(initial.positions)[0],pos=initial.positions[coin],dir=pos.d;
const other=pairs.find(s=>s!==coin);
const idle=()=>{const d=create(initial.start);d.count=1;d.last=initial.last;return d};
const anchor=Math.ceil(initial.last/SPAN)*SPAN+M+14000;
let now=anchor,asked=[],opts={},tested=0;
Date.now=()=>now;
const px=s=>+(opts.price?.[s]??(s===coin?pos.entry:ref(s)));
const q=(data,code='0')=>Response.json({code,data});
globalThis.fetch=async (url,init)=>{
 const k=url.pathname.slice('/api/v5/'.length),i=url.searchParams.get('instId'),s=i.slice(0,3)+'USDT';
 assert(pairs.includes(s)&&url.origin==='https://www.okx.com'&&init.method==='GET'&&init.redirect==='manual');
 asked.push([s,k]);
 const lastMin=Math.floor(now/M)*M-M,v=String(px(s)),form={instId:i,instType:'SWAP',markPx:v,last:v,px:v,sz:'1',side:'sell',ts:String(now-200)};
 if(k==='public/mark-price')return q([{...form,...opts.mark}]);
 if(k.includes('mark-price-candles')&&url.searchParams.get('bar')==='1m'){
  const r=[String(lastMin),v,v,v,v,'1'];
  if(opts.candleBad&&(k==='market/mark-price-candles'||opts.candleBad===2))r[5]='0';
  return q([r]);
 }
 if(['market/candles','market/history-candles'].includes(k)){
  if(opts.rejectHist&&k==='market/history-candles')return q([], '50011');
  return q(Array.from({length:21},(_,j)=>[String(+url.searchParams.get('after')-(j+1)*SPAN),'1','1','1','1',j?'10':'40','1','1','1']));
 }
 assert(['market/ticker','market/trades','market/history-trades'].includes(k),k);
 if(k!=='market/ticker')assert.equal(url.searchParams.get('limit'),'1');
 const action=opts.steps?.[k]??opts.all;
 if(action==='timeout')throw new DOMException('test','TimeoutError');
 if(action==='429')return new Response('',{status:429,headers:{'Retry-After':'175'}});
 if(action==='50011')return q([],'50011');
 if(action==='empty')return q([]);
 if(action==='bad json')return new Response('bad json');
 if(action==='wait'){now+=32000;return q([form])}
 if(action==='drop')throw Error('offline');
 return q([{...form,...action}]);
};
async function run(config={},copy=structuredClone(initial),side={},observer=observe,delta=0){
 asked=[];now=anchor+delta;opts=config;
 const bar=Math.floor(now/SPAN)*SPAN;
 const cache={hour:Math.floor(now/H)*H,readyBar:bar,inds:ind(bar,side),fundNext:now+H,rules};
 const obs=await observer(copy,cache);
 const quotes=obs.quotes;
 if(copy.feed)for(const st of Object.values(copy.feed.symbols)){
  assert(st.valid+st.missed===st.needed&&st.ticker+st.trades+st.history===st.valid&&st.trades+st.history===st.recovered);
 }
 tested++;return {d:copy,obs,tape:structuredClone(asked),quotes,stat:copy.feed?.symbols[coin]};
}
const take=pos.take+dir*5*pos.tick,stop=pos.stop-dir*5*pos.tick;
for(const [steps,source] of [[{},'ticker'],[{'market/ticker':'429'},'trades'],[{'market/ticker':'50011','market/trades':'timeout'},'history']]){
 const {d,obs,quotes,stat}=await run({steps,price:{[coin]:take}});
 assert.equal(quotes[coin].source,source);assert.equal(obs.warning,'');assert.equal(obs.allow,true);
 assert.equal(stat.valid,1);assert.equal(stat.recovered,+(source!=='ticker'));
 tick(d,obs);check(d);
 assert.equal(d.ledger.at(-1).reason,'主动止盈');assert(d.ledger.at(-1).net>=pos.goal);
}
for(const [err,category] of [['429','http429'],['50011','okx50011'],['timeout','timeout'],['drop','network'],['bad json','format'],['empty','empty'],[{ts:String(anchor-30000)},'stale'],[{ts:String(anchor+5)},'future'],[{ts:'abc'},'time'],[{instId:'DOGE-USDT-SWAP'},'symbol'],[{instType:'SPOT'},'symbol'],[{last:'0'},'price'],[{last:'NaN'},'price'],[{last:'Infinity'},'price'],[{last:String(pos.entry*1.02)},'spread']]){
 const a=await run({steps:{'market/ticker':err}});
 assert.equal(a.quotes[coin].source,'trades');assert.equal(a.stat.lastError.why,category);
}
for(const action of [{px:'-1'},{ts:String(anchor-30000)},{side:'wrong'},{sz:0},{instId:'BTC-USD-FUTURES'},{px:String(pos.entry*.98)}]){
 const a=await run({steps:{'market/ticker':'timeout','market/trades':action}});
 assert.equal(a.quotes[coin].source,'history');
}
for(const target of [take,stop]){
 const {d,obs,quotes,stat}=await run({all:'timeout',price:{[coin]:target}});
 assert(!obs.allow&&obs.warning&&quotes[coin].trade===null&&stat.missed===1);tick(d,obs);check(d);
 if(target===take){assert.equal(d.closed,initial.closed);assert(d.positions[coin])}
 else{assert.equal(d.ledger.at(-1).reason,'止损');assert(d.ledger.at(-1).proxy)}
}
{
 const {d}=await run({steps:{'market/ticker':'429'}});
 assert.equal(d.feed.lanes.ticker.until,anchor+175000);
 const second=await run({},d,{},observe,M);assert.equal(second.quotes[coin].source,'trades');assert.equal(second.stat.skipped,1);
 assert(!asked.some(r=>r[1]==='market/ticker'));
 const third=await run({},d,{},observe,3*M);assert.equal(third.quotes[coin].source,'ticker');assert.equal(d.feed.lanes.ticker.streak,0);
}
{
 const a=await run({candleBad:1});
 assert(a.obs.candles[coin]&&a.stat.candleRecovered===1&&a.obs.allow);
 const b=await run({candleBad:2});
 assert(!b.obs.allow&&b.stat.candleMissed===1&&!b.obs.candles[coin]&&b.quotes[coin].trade);
 const c=await run({},idle());assert.deepEqual(c.tape.map(c=>c[1]),['public/mark-price','public/mark-price']);assert.deepEqual(c.d.feed.symbols,{});
 await assert.rejects(()=>run({mark:{ts:anchor-30001}}),/标记价过期/);
 await assert.rejects(()=>run({mark:{instId:'BTC-USDT'}}),/合约标识异常/);
}
{
 const a=await run({all:'empty'},idle(),{[ETH]:1});
 tick(a.d,a.obs);check(a.d);assert(!a.d.entries);
 const b=await run({steps:{'market/ticker':'drop'},price:{[ETH]:1500}},idle(),{[ETH]:1});
 tick(b.d,b.obs);check(b.d);assert.equal(b.d.entries,1);assert.equal(b.quotes[ETH].source,'trades');
 const c=await run({steps:{'market/ticker':'50011'},price:{[ETH]:1500,[BTC]:49000}},idle(),{[ETH]:1,[BTC]:1});
 tick(c.d,c.obs);check(c.d);assert.equal(c.d.entries,2);
}
{
 // If both quote attempts are good, trading results and account state must remain identical.
 for(const price of [take,stop,pos.entry]){
  const args={price:{[coin]:price}};
  const a=await run(args,structuredClone(initial),{},priorObserve);
  const b=await run(args);
  priorTick(a.d,a.obs);tick(b.d,b.obs);check(b.d);
  for(const k of ['ledger','eq','fees','funding','realized','policy','issues','curve','events','status','positions','used','queue'])assert.deepEqual(b.d[k],a.d[k],k);
 }
}
{
 const a=await run({});tick(a.d,a.obs);check(a.d);
 const b=await run({all:'drop'},a.d,{},observe,M);assert.equal(b.quotes[coin].trade,null);tick(b.d,b.obs);check(b.d);assert(!b.d.quotes[coin].trade);
}
{
 // Sealed volume bars remain mandatory. A throttled history route must not delay a healthy route.
 const d=idle();now=anchor;const nowBar=Math.floor(now/SPAN)*SPAN;
 const cache={hour:Math.floor(now/H)*H,rules,fundNext:now+3*H};
 function prepare(bar){
  const rows=Array.from({length:32},(_,j)=>[bar-(32-j)*SPAN,100,100.3,99.7,100]);
  const hours=Array.from({length:100},(_,j)=>[Math.floor(bar/H)*H-(100-j)*H,80+j*.2,80+j*.2+.5,80+j*.2-.5,80+j*.2]);
  rows.at(-2)[2]=101;rows.at(-2)[4]=100.8;rows.at(-1)[2]=101.5;rows.at(-1)[4]=101.4;
  cache.hours=obj(()=>hours);cache.batch={bar,...obj(()=>pricePlan(rows,hours))};
 }
 opts={rejectHist:true};asked=[];prepare(nowBar);
 let obs=await observe(d,cache);assert(obs.allow&&d.volume.valid===2&&d.volume.limited===1);
 assert.equal(cache.volumeRoute,'recent');
 now+=SPAN;asked=[];prepare(nowBar+SPAN);cache.hour=Math.floor(now/H)*H;obs=await observe(d,cache);
 assert(!asked.some(([s,k])=>k==='market/history-candles')&&obs.allow&&d.volume.valid===4);tested+=2;
}
console.log('PASS feed cases',tested,'mode',fromAccount?'offline snapshot copy':'synthetic','TP/SL, cooldown, all missing, parity and sealed volume');
