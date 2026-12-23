import assert from 'node:assert/strict';
import {check,cycle,H,FIVE,M,DAY,pairs,finish,settle} from '../../outputs/Tide50Cloud/engine.mjs';
import {createPaper,refresh} from '../../outputs/Tide50Cloud/okx.mjs';
import {FROM,RUN} from '../../outputs/Tide50Cloud/rules.mjs';
import fs from 'node:fs';import vm from 'node:vm';
const all=fn=>Object.fromEntries(pairs.map(s=>[s,fn(s)]));
const rule={step:.001,minqty:.001,maxqty:1e6,tick:.01,minimum:0};
let now=FROM+4*H+32000,calls=0,broken=false,stale=false;
Date.now=()=>now;
const d=createPaper();
globalThis.fetch=async (url,opts)=>{
 calls++;assert.equal(url.origin,'https://www.okx.com');assert.equal(opts.method,'GET');
 const q=url.searchParams,instId=q.get('instId'),path=url.pathname.split('/').at(-1);
 const obj={instType:'SWAP',instId},stop=Number(q.get('after')),n=Number(q.get('limit')),span=q.get('bar')==='1H'?H:FIVE;
 if(path==='mark-price-candles'&&span===FIVE&&broken&&instId.startsWith('BTC'))return new Response('',{status:429});
 let data=path==='mark-price-candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,101,99,100,'1']):
 path==='instruments'?[{...obj,state:'live',ctType:'linear',ctValCcy:instId.split('-')[0],settleCcy:'USDT',lever:'50',ctVal:'.01',ctMult:'1',minSz:'1',lotSz:'1',maxMktSz:'100',tickSz:'.01'}]:
 path==='funding-rate-history'?[{...obj,fundingTime:Math.floor(now/H)*H,realizedRate:'.0001'}]:
 path==='mark-price'?[{...obj,markPx:100,ts:now-(stale?70000:0)}]:null;
 assert(data);return Response.json({code:'0',data});
};
let c=await refresh(d,null);check(d,now);assert.equal(calls,25);d.cloudCount=1;
assert.equal(d.version,RUN);assert.equal(d.end,now+15*DAY);
const old=d.signalClose;
now+=M;assert.equal(await refresh(d,c),c);assert.equal(calls,30);
now+=4*M;broken=true;c=await refresh(d,c);assert(d.message.includes('429'));assert.equal(d.signalClose,old);
assert.equal(d.accounts.base.status.BTCUSDT,'等待完整行情');assert.notEqual(d.accounts.base.status.ETHUSDT,'等待完整行情');
broken=false;now+=M;c=await refresh(d,c);assert.equal(d.message,'');assert.equal(d.signalClose,old+FIVE);
now+=9*M;c=await refresh(d,c);assert.equal(c.inds.BTCUSDT.base.bar,old+3*FIVE);
now+=45*M;c=await refresh(d,c);assert.equal(c.bar,old+H);check(d,now);
stale=true;now+=M;await assert.rejects(refresh(structuredClone(d),c),/标记价格过期/);
for(const a of Object.values(d.accounts)){
 const side=a.kind==='base'?-1:1,px=all(()=>100),rules=all(()=>rule);
 const inds=all(s=>({[a.kind]:{bar:now,trend:side,close:100,side,atr:.3,setup:'测试'}}));
 cycle(a,now,inds,px,rules,now);assert.equal(a.ledger.length,0);
 cycle(a,now,inds,px,rules);assert.equal(a.ledger.length,1);
 cycle(a,now+M,inds,px,rules);assert.equal(a.ledger.length,1);
 const pos=a.positions.BTCUSDT;
 assert.deepEqual([pos.notional,pos.initialMargin,pos.leverage,pos.fee],[150,5,30,.075]);
 assert(Math.abs(pos.qty*pos.entry-side*150)<1e-8);
 assert.deepEqual(a.ledger[0].slice(9),[150,5,30]);
 const day=structuredClone(a);cycle(day,now+2*M,null,{...px,BTCUSDT:100-side*.35},rules);assert.equal(day.ledger.at(-1)[8],'日风险退出');
 const copy=structuredClone(a);cycle(copy,now+2*M,null,{...px,BTCUSDT:100-side*3},rules);assert.equal(copy.ledger.at(-1)[8],'累计风险退出');
 cycle(a,now+(side>0?120:720)*M,null,px,rules);assert.equal(a.ledger.at(-1)[8],'持仓超时');assert(Math.abs(a.ledger.at(-1)[7]+.33)<.001);
 a.entries=2;cycle(a,now+13*H,inds,px,rules);assert.equal(a.status.ETHUSDT,'已达日上限');
}
settle(d,'BTCUSDT',now+M,.0002,100);check(d,now+13*H);
finish(d,d.end,'test');assert(d.complete);
const phone=fs.readFileSync(new URL('../../outputs/Tide50Cloud/mobile.html',import.meta.url),'utf8');
new vm.Script(phone.split('<script nonce="TIDENONCE">')[1].split('</script>')[0]);
console.log('OK start, quote freshness, partial 429 and retry, 5/15/60m rollover, both sides, single exposure, caps, 150U, daily and total exits, expiry, funding, mobile JS');
