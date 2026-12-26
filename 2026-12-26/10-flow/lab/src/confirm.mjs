// Price confirmation after one complete quarter. All references are to sealed past bars.
import assert from 'node:assert/strict';
import {sig} from './range.mjs';
import {x,bars,pairs,begin,until,Q} from './inputs.mjs';
export {sig};
export const plans=['A','S','AS','P','AP','C','CP','L','LP','U','E'];
const ids=['P','AP','C','CP','L','LP','U','E'];
export const candidates=[];
for(const s of pairs)for(let t=begin;t<until;t+=Q){
 const cur=sig.get(t)[s],prev=sig.get(t-Q)?.[s],q=bars(x[s],t,Q,1).at(-1);
 assert(q[0]+Q===t&&q[4]===cur.close);
 cur.extras={};
 for(const field of ['type','start','code','edges'])for(const key of ids)delete cur[field][key];
 function add(id,src,k){
  assert(!cur.code[id]&&src.bar<=t);
  cur.code[id]=src.code[k];cur.type[id]=src.type[k];cur.start[id]=src.start[k];cur.edges[id]=src.edges[k];
  cur.extras[id]={atr:src.atr,box:src.box,origin:src.bar,reference:src.close};
 }
 const btcShort=v=>s==='BTCUSDT'&&v?.code.B===-1;
 if(cur.code.B)for(const id of ['AP','L','LP','U','E'])add(id,cur,'B');
 if(btcShort(cur))for(const id of ['C','CP'])add(id,cur,'B');
 if(prev?.code.B&&!btcShort(prev)){
  const d=prev.code.B,distance=d*(cur.close-prev.close);
  if(d*(cur.close-prev.edges.B)>0&&d*cur.trend>=0&&distance>0&&distance<=.5*prev.atr){
   for(const id of ['C','CP'])if(!cur.code[id])add(id,prev,'B');
  }
 }
 if(prev?.code.S){
  const d=prev.code.S,edge=prev.edges.S;
  const noRebreak=d*(q[d>0?3:2]-edge)>=0;
  const advance=d*(cur.close-prev.close)>0,sameSide=d*(cur.close-prev.box.mid)<0,flat=cur.er<.30;
  const reason=!noRebreak?'again':!advance?'stalled':!sameSide?'mid':!flat?'trend':'ok';
  candidates.push({s,t,prior:prev.bar,d,edge,old:prev.close,now:cur.close,low:q[3],high:q[2],reason});
  if(reason==='ok'){
   for(const id of ['P','AP','CP','LP'])if(!cur.code[id])add(id,prev,'S');
  }
 }
 for(const id of ids)if(cur.code[id]){
  const a=cur.extras[id];
  assert(a.origin===t||a.origin===t-Q);
  if(cur.type[id]==='range')assert(a.box.crossed&&a.origin===t-Q);
  else if(['C','CP'].includes(id)&&!btcShort(cur))assert(a.origin===t-Q);
 }
}

for(const s of pairs)for(let t=begin;t<until;t+=Q){
 const f=sig.get(t)[s];
 for(const k of ['type','start','code','edges'])delete f[k].H;
 const base=f.code.C?'C':f.code.L?'L':null;
 if(!base)continue;
 for(const k of ['type','start','code','edges'])f[k].H=f[k][base];
 f.extras.H={...f.extras[base],method:base};
}
