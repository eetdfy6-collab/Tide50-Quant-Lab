import fs from 'node:fs';
import assert from 'node:assert/strict';
const src=fs.readFileSync(new URL('./paper.mjs',import.meta.url),'utf8').replace("'./candidate.mjs'","'"+new URL('./candidate.mjs',import.meta.url).href+"'")+'\nexport {enter,submit,endOrder};';
const e=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
const pkt=JSON.parse(fs.readFileSync('example.json','utf8'));
const t=pkt.t,bar=t-15*e.M,k='ETHUSDT',PX=pkt.feed[k].quote.trade;
const s=e.create(t-e.DAY,100*e.DAY);
Object.assign(s,{rejections:[],tag:'guard',arm:'D',path:'U',oneSide:-1,halt:false,fresh:true,orders:{},orderLog:[],lastFlat:{},pass:()=>true,filter:()=>'pass',variant:'P'});
s.quotes=Object.fromEntries(e.pairs.map(k=>[k,{...pkt.feed[k].quote,askSize:50,bidSize:50}]));
const info={s:k,bar,reference:PX,close:PX,atr:PX*.005,code:{B:-1},type:{B:'retest'},start:{B:bar},edges:{B:PX*1.005},origin:'fast',extreme:PX*1.002};
const r=pkt.rules[k];
assert.equal(e.submit(s,k,t,info,r,info.close),'posted');
e.endOrder(s,k,t+e.M,'manualCancel');
assert(!s.orders[k]&&s.entries===0&&s.cash===50&&s.orderLog[0].status==='manualCancel');
console.log('PASS synthetic post and cancel, no balance effect');
for(const [patch,reason]of [[{oneSide:1},'方向限制'],[{halt:true},'手动熔断'],[{fresh:false},'断线恢复中']]){
 const a={...s,...patch};assert.equal(e.enter(a,k,t,info,r),reason);assert.equal(a.entries,0);
}
s.quotes[k].bidSize=0;assert.equal(e.enter(s,k,t,info,r),'盘口首档数量不足');s.quotes[k].bidSize=50;
console.log('PASS direction, halt, disconnect, depth reject');
assert.equal(e.enter(s,k,t,info,r),'管理持仓');e.check(s);assert(s.positions[k].q<0);
s.halt=true;s.quotes[k].trade*=1.01;s.quotes[k].price=s.quotes[k].trade;e.finish(s,t+e.M,'test');e.check(s);
assert.equal(s.closed,1);assert(s.cash<50);
console.log('PASS entry, shutdown permits paper exit, fees and positions reconcile');
