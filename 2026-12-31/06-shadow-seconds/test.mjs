import assert from 'node:assert/strict';
import {DAY,MINUTE,SecondTape,scopes,decode,budget} from './tape.mjs';

const base=DAY*20800, t=base+MINUTE, end=t+3500;
const sample=(status={},positions=[],extra={})=>({t,seen:t+16000,fresh:true,halt:false,
  signalCheck:{evaluated:true},indicators:{ETHUSDT:{signal:-1}},
  accounts:{tripleShort:{status,positions,complete:false}},...extra});
const now=t+22000;
assert.deepEqual(scopes(sample(),now),{});
assert.deepEqual(scopes(sample({ETHUSDT:'信号已用'}),now),{});
assert.deepEqual(scopes(sample({ETHUSDT:'等待执行'}),now).ETHUSDT.why,[['tripleShort','entry']]);
assert.deepEqual(scopes(sample({BTCUSDT:'等待 BTC 反弹'}),now).BTCUSDT.why,[['tripleShort','rebound']]);
assert.deepEqual(scopes(sample({ETHUSDT:'等待回踩'}),now).ETHUSDT.why,[['tripleShort','retest']]);
assert.deepEqual(scopes(sample({},['BTCUSDT'],{fresh:false}),now,true).BTCUSDT.why,[['tripleShort','hold']]);
assert.deepEqual(scopes(sample({ETHUSDT:'等待执行'},[],{fresh:false}),now),{});
assert.deepEqual(scopes(sample({ETHUSDT:'等待执行'}),now,true),{});
assert.deepEqual(scopes(sample({},['ETHUSDT']),t+91000),{});
assert.deepEqual(scopes(sample({},['ETHUSDT'],{accounts:{tripleShort:{positions:['ETHUSDT'],complete:true}}}),now),{});

const data=(channel, at, symbol='ETH-USDT-SWAP',extra={})=>JSON.stringify({arg:{channel,instId:symbol},data:[{
  ts:String(at),markPx:'3000.01',bids:[['2999.98','2']],asks:[['3000.02','3']],px:'3000.01',sz:'1',side:'buy',...extra}]});
assert.equal(decode(data('books5',t-4001),t).length,0);
assert.equal(decode(data('books5',t,'ETH-USDT-SWAP',{asks:[['2999.0','3']]}),t).length,0);
assert.equal(decode(data('mark-price',t+1001),t).length,0);
assert.equal(decode('pong',t).length,0);
assert.equal(decode(data('trades',t,'DOGE-USDT-SWAP'),t).length,0);

const captured=[];
const tape=new SecondTape(r=>captured.push(r));
tape.accept(data('mark-price',t+50),t+100);
tape.flush(t+1000);
assert.equal(captured.length,0);
tape.update({ETHUSDT:{expiry:end,why:[['tripleShort','entry']]}},t+1000);
tape.accept(data('mark-price',t+1200),t+1400);
tape.accept(data('books5',t+1210),t+1500);
tape.accept(data('trades',t+1300),t+1600);
tape.accept(data('mark-price',t+1290,'BTC-USDT-SWAP'),t+1650);
tape.flush(t+2000);
assert.deepEqual(captured,[[t+1000,'ETHUSDT',[['tripleShort','entry']],
  [200,400,3000.01],[210,500,2999.98,3000.02,2,3],[300,600,3000.01,1,1]]]);
tape.flush(t+2250);assert.equal(captured.length,1);
tape.accept(data('mark-price',t+3250),t+3300);
tape.flush(t+4000);assert.equal(captured.length,1,'partly outside eligible period');
tape.update({BTCUSDT:{expiry:t+19000,why:[['tripleShort','hold']]}},t+4000);
tape.accept(data('trades',t+4700,'BTC-USDT-SWAP'),t+4800);
tape.flush(t+5000);assert.deepEqual(captured.at(-1),[t+4000,'BTCUSDT',[['tripleShort','hold']],null,null,[700,800,3000.01,1,1]]);
tape.flush(t+6000);assert.equal(captured.length,2,'no filled-in gap');
tape.accept(data('trades',t+6500,'BTC-USDT-SWAP'),t+6900);
tape.accept(data('mark-price',t+7100,'BTC-USDT-SWAP'),t+7105);
tape.flush(t+8000);assert.equal(captured.at(-2)[3],null,'next quote must not affect past second');
tape.reset(t+8100);
tape.accept(data('trades',t+8400,'BTC-USDT-SWAP'),t+8400);
tape.flush(t+9000);assert.equal(captured.length,4,'flat or expired captures nothing');

assert.equal(budget({now:t,end:t+MINUTE,storageBytes:0}).seconds,60);
assert.equal(budget({now:t,used:21591,end:t+MINUTE,storageBytes:0}).seconds,9);
assert.equal(budget({now:base+DAY-3000,end:base+2*DAY,storageBytes:0}).seconds,3);
assert.equal(budget({now:t,used:21600,end:t+MINUTE,storageBytes:0}).seconds,0);
assert.equal(budget({now:t,end:t+MINUTE,storageBytes:450*1024**2}).reason,'storage_limit');
console.log('PASS signal and holding gates, per-symbol filtering, timestamp causality, stale feeds and no synthetic fills, position-only halt, daily and storage caps');
