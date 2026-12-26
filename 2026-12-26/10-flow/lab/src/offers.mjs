// Offline paper experiment only. No deployment or exchange API access.
// Input: 32 fully closed 15m mark candles, 100 hourly candles, and either
// null (price screening) or 21 matched arrays of [timestamp, volume].
import {derive as screen} from '../../prior/archive/prior/base/prior/frozen/base/archive/frozen/core/adaptive.mjs';
export const derive=(rows,hours,volumes)=>screen(rows,hours,volumes,'surge');
const M=60_000;
const allowed=new Set(['BTCUSDT','ETHUSDT']);
// State belongs to one replay. A cross-symbol duplicate is blocked by the simulator.
// One pending signal per symbol. Never infer zero volume for a missing candle.
export function offersAt({t,queue,marks,indicators,held,used,candidates,delay,mode,rejectBounce}){
 const offers=new Map();
 for(const [s,orig] of queue){
  if(!allowed.has(s)||orig.code[mode]!==-1||s!=='BTCUSDT')throw Error('invalid pending order');
  if(t-orig.bar>=60*M){queue.delete(s);continue}
  if(t<=orig.bar+delay*M)continue;
  const last=marks[s].m.get(t-M),level=orig.close*1.008;
  if(!last||last[0]!==t-M)throw Error('missing mark price');
  if(rejectBounce){
   if(orig.hitAt===undefined){if(last[2]>=level)orig.hitAt=t;continue}
   if(t<=orig.hitAt||last[4]>=last[1]||last[4]>=level)continue;
  }
  if(rejectBounce||last[2]>=level){
   queue.delete(s);
   if(!held.has(s)&&indicators[s].trend<=0)offers.set(s,{...orig,close:level,type:{[mode]:'wait'}});
  }
 }
 for(const s of candidates){
  const a=indicators[s],side=a.code[mode];
  if(!allowed.has(s)||![-1,1].includes(side))throw Error('unsupported price signal');
  if(queue.has(s)||offers.has(s)||held.has(s)||used[s]===a.bar)continue;
  const extended=['JX','KX','JR'].includes(mode)&&!(s==='BTCUSDT'&&side<0);
   if(t<a.bar+delay*M||t-a.bar>=(extended?15:5)*M)continue;
  if(s==='BTCUSDT'&&side<0&&a.type[mode]!=='range'){queue.set(s,{...a});used[s]=a.bar}
  else offers.set(s,a);
 }
 return offers;
}
// The caller must still enforce the 0.5% deviation guard, portfolio limits,
// contract rounding and sufficient margin before assuming a fill.
