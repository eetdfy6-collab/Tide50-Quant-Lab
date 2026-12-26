import {tick,create,M,SPAN} from './reference/engine.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const files=fs.readdirSync('snapshots').filter(x=>x.endsWith('.json')).sort();
const states=files.map(x=>JSON.parse(fs.readFileSync('snapshots/'+x)));
const sample=states.find(z=>z.positions.BTCUSDT&&!z.quotes.BTCUSDT.trade);
assert(sample);
function test(flag,hasTrade){
 const d={...create(sample.start),...structuredClone(sample)},p=d.positions.BTCUSDT;
 d.cash=100+d.funding-d.fees;
 d.events=[];d.queue={};d.waiting={};d.used={};
 const t=d.last+M,price=flag==='take'?p.take-10:p.stop+10;
 const quotes={BTCUSDT:{price,trade:hasTrade?price:null,ts:t},ETHUSDT:{price:1600,ts:t}};
 tick(d,{quotes,t,allow:false,warning:'offline test'});
 return [d.ledger.at(-1).reason,d.closed,d.fallback]
}
assert.deepEqual(test('take',true),['主动止盈',1,0]);
assert.deepEqual(test('take',false),['wait',0,0]);
assert.deepEqual(test('stop',false),['止损',1,1]);
assert.deepEqual(test('stop',true),['止损',1,0]);
console.log('PASS offline mock: no trade quote blocks TP, mark-based stop can execute. Four cases.');
