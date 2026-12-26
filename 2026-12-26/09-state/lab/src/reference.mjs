import {sig} from './source-signals.mjs';
import {x,pairs,begin,until,Q,H} from './inputs.mjs';
import assert from 'node:assert/strict';
export {sig};
export const models={
  base:{id:'J'},
  pull:{id:'B'},
  tight:{id:'J',risk:.01},
  sized:{id:'J',risk:.02},
  lock:{id:'J',ladder:true},
  combo:{id:'B',ladder:true,risk:.02},
  unchangedSize:{id:'B',ladder:true}
};
// B is a working copy with the same execution-side quote check as J, but a delayed entry when ER is low.
for(const s of pairs){
 let pending=null,er=0,delayed=0,dir24=0;
 for(let t=begin;t<until;t+=Q){
  const f=sig.get(t)[s],d=f.code.J;
  if(t%H===0){
   const closes=Array.from({length:25},(_,k)=>x[s].hour.get(t-(25-k)*H)[4]);
   dir24=Math.sign(closes.at(-1)-closes[0]);
   const total=closes.slice(1).reduce((sum,close,k)=>sum+Math.abs(close-closes[k]),0);
   er=total?Math.abs(closes.at(-1)-closes[0])/total:0;
   assert(Number.isFinite(er)&&er>=0&&er<=1.0000001);
  }
  f.er=er;f.dir24=dir24;
  for(const k of ['code','start','edges','type'])delete f[k].B;
  const onlyIf=(side,origin,edge,kind)=>{
   f.code.B=side;f.start.B=origin;f.edges.B=edge;f.type.B=kind;
   assert(origin<=t&&t-origin<=4*Q&&Number.isFinite(edge));
  };
  const delay=d&&!(s==='BTCUSDT'&&d<0)&&f.type.J!=='pullback'&&f.er<.30;
  if(delay)delayed++;
  if(d&&!delay){
   onlyIf(d,t,f.edges.J,f.type.J);
   pending=null;continue;
  }
  if(pending){
   const {edge,dir,time,atr}=pending;
   const extreme=Array.from({length:15},(_,i)=>x[s].m.get(t-(i+1)*60000)[dir>0?3:2]);
   const price=dir>0?Math.min(...extreme):Math.max(...extreme);
   if(dir*(f.close-edge)<=0||f.trend*dir<0||t-time>4*Q)pending=null;
   else if(dir*(price-edge)<=.25*atr){
    onlyIf(dir,time,edge,'retest');pending=null;
   }else if(t-time>=4*Q)pending=null;
  }
  if(delay&&!pending&&!f.code.B)pending={edge:f.edges.J,dir:d,time:t,atr:f.atr};
 }
 assert(delayed>=0);console.log('WAIT candidates',s,delayed);
}
