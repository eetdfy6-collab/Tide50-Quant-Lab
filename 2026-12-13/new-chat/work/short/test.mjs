import {refresh} from '../../outputs/Tide50Cloud/okx.mjs';
import {pairs,cycle,check,H,FIVE,M,finish} from '../../outputs/Tide50Cloud/engine.mjs';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const d=JSON.parse(readFileSync(new URL('./v1-snapshot.json',import.meta.url))).state;
const start=d.start,end=d.end,count=d.count;
let now=Math.floor(d.last/H)*H+H+9000,broken=false,stale=false;
Date.now=()=>now;
const all=fn=>Object.fromEntries(pairs.map(s=>[s,fn(s)]));
const rule={step:.001,minqty:.001,maxqty:1e6,tick:.01,minimum:0};
let calls=0;
globalThis.fetch=async url=>{
 assert.equal(url.origin,'https://www.okx.com');
 const q=url.searchParams,instId=q.get('instId'),path=url.pathname.split('/').at(-1);
 const obj={instType:'SWAP',instId};
 const stop=Number(q.get('after')),n=Number(q.get('limit')),span=q.get('bar')==='1H'?H:FIVE;
 if(path==='mark-price-candles'&&span===FIVE){calls++;if(broken)return new Response('',{status:429})}
 let data=path==='mark-price-candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,101,99,100,'1']):
 path==='instruments'?[{...obj,state:'live',ctType:'linear',ctValCcy:instId.split('-')[0],settleCcy:'USDT',lever:'50',ctVal:'.01',ctMult:'1',minSz:'1',lotSz:'1',maxMktSz:'100',tickSz:'.01'}]:
 path==='funding-rate-history'?[{...obj,fundingTime:Math.floor(now/H)*H,realizedRate:'.0001'}]:
 path==='mark-price'?[{...obj,markPx:100,ts:now-(stale?70000:0)}]:null;
 assert(data);return Response.json({code:'0',data});
};
const base=Math.floor(now/H)*H;
const prior={bar:base,rules:all(()=>rule),history:all(()=>Array.from({length:336},(_,j)=>[base-(336-j)*H,100,101,99,100]))};
let c=await refresh(d,prior);check(d,now);assert.equal(calls,5);
assert.equal(d.switchAt,now);assert.equal(d.count,count+1);assert.equal(d.end,end);assert.equal(d.start,start);
const sw=d.switchAt;
now+=M;assert.equal(await refresh(d,c),c);assert.equal(calls,5);
now+=4*M;broken=true;c=await refresh(d,c);assert(d.message.includes('429'));assert.equal(d.accounts.base.status.BTCUSDT,'等待完整行情');
broken=false;now+=M;c=await refresh(d,c);assert.equal(d.message,'');assert.equal(c.fiveEnd,base+FIVE);assert.equal(d.switchAt,sw);
now+=9*M;c=await refresh(d,c);assert.equal(c.inds.BTCUSDT.base.bar,base+3*FIVE);
now+=45*M;c=await refresh(d,c);assert.equal(c.bar,base+H);check(d,now);
stale=true;now+=M;await assert.rejects(refresh(structuredClone(d),c),/标记价格过期/);
for(const a of Object.values(d.accounts)){
 const side=a.kind==='base'?-1:1,px=all(()=>100),rules=all(()=>rule);
 const inds=all(s=>({[a.kind]:{bar:now,fast:100+side,slow:100,close:100,side:s==='BTCUSDT'?side:0,reason:'等',atr:.3,setup:'测试'}}));
 cycle(a,now,inds,px,rules);assert.equal(a.ledger.length,1);
 cycle(a,now+M,inds,px,rules);assert.equal(a.ledger.length,1);
 const copy=structuredClone(a);cycle(copy,now+2*M,null,{...px,BTCUSDT:100-side*3},rules);assert.equal(copy.ledger.at(-1)[8],'止损');
 cycle(a,now+(side>0?90:480)*M,null,px,rules);assert.equal(a.ledger.at(-1)[8],'持仓超时');
 a.entries=side>0?5:4;cycle(a,now+M,inds,px,rules);assert.equal(a.status.ETHUSDT,'已达日上限');
}
check(d,now);finish(d,end,'test');assert(d.complete);
console.log('OK migration, 5m/15m/1h rollover, failure recovery, stale quotes, long/short, stop loss, timeout, caps and finish');
