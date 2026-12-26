import fs from 'node:fs';
import assert from 'node:assert/strict';
import {choose} from './backup.mjs';
let n=0,ok=0;
for(const f of fs.readdirSync('public')){
 const a=JSON.parse(fs.readFileSync('public/'+f));
 for(const s of ['BTC','ETH']){
  const [tick,trade]=a.filter(v=>v.s===s);
  const id=s+'-USDT-SWAP',now=Math.max(tick.end,trade.end),hint=Number(tick.data.data[0].last);
  assert.equal(choose(id,now,hint,tick.data,trade.data)?.feed,'ticker');
  const alt=choose(id,now,hint,null,trade.data);assert.equal(alt?.feed,'trades');ok++;
  const mismatch=s==='BTC'?'ETH-USDT-SWAP':'BTC-USDT-SWAP';
  for(const edit of [{ts:String(now-30001)},{ts:String(now+1)},{instId:mismatch},{px:'0'},{px:'NaN'},{px:String(hint*1.5)},{sz:'0'},{side:'?'}]){
   const fake=structuredClone(trade.data);Object.assign(fake.data[0],edit);assert.equal(choose(id,now,hint,null,fake),null);n++;
  }
  assert.equal(choose(id,now,hint,null,null),null);n++;
 }
}
console.log('PASS quote checks',ok,'paired snapshots',n,'rejected stale or invalid cases');
