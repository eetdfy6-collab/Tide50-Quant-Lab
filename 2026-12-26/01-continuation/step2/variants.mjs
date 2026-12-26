import assert from 'node:assert/strict';
import {sig} from './reference.mjs';
import {x,begin,until,Q,FIVE,H,pairs} from './inputs.mjs';
export {sig};
export const plans={A:'B',G:'R'};
export const shortFrames=new Map();
const pending={K:{},L:{},P:{}};
for(let t=begin;t<until;t+=FIVE){
 const qbar=Math.floor(t/Q)*Q,group=sig.get(qbar),row={};
 for(const s of pairs){
  const v=group[s],m=x[s].five.get(t-FIVE),d=t===qbar?v.code.J:null;
  assert(m[0]+FIVE===t&&v.bar===qbar&&qbar<=t);
  const f={...v,bar:t,qbar,qclose:v.close,close:m[4],start:{},code:{},edges:{},type:{}};
  if(t===qbar)assert.equal(f.close,v.close);
  const delay=d&&!(s==='BTCUSDT'&&d<0)&&v.type.J!=='pullback'&&v.er<.30;
  for(const k of ['K','L','P']){
   const add=(dir,setup,kind,edge)=>{
    assert(!f.code[k]&&setup<=t&&t-setup<=H);
    f.start[k]=setup;f.code[k]=dir;f.type[k]=kind;f.edges[k]=edge;
   };
   if(d&&!delay){add(d,t,v.type.J,v.edges.J);delete pending[k][s];continue}
   const p=pending[k][s];
   if(p){
    const delta=p.dir*(f.close-p.edge),dt=t-p.t;
    if(dt>H||v.trend*p.dir<0||(t===qbar&&delta<=0)){delete pending[k][s]}
    else{
     const touch=p.dir*(m[p.dir>0?3:2]-p.edge)<=.25*p.atr;
     p.outside=p.outside&&delta>0;
     const extension=p.dir*(f.close-p.price);
     if(touch&&delta>0){
      add(p.dir,p.t,'retest5',p.edge);delete pending[k][s];
     }else if(dt===2*FIVE&&p.outside&&extension>=0&&extension<=.5*p.atr&&(k==='L'||(k==='P'&&p.synced))){
      add(p.dir,p.t,'continue',p.edge);f.originPrice=p.price;f.anchorATR=p.atr;delete pending[k][s];
     }else if(dt===H)delete pending[k][s];
    }
   }
   if(delay&&!pending[k][s]&&!f.code[k]){
    const other=group[pairs.find(z=>z!==s)];
    pending[k][s]={dir:d,price:v.close,edge:v.edges.J,atr:v.atr,t,outside:true,synced:v.v>=3&&other.trend===d};
   }
  }
  row[s]=f;
 }
 shortFrames.set(t,row);
}
// Fold one early confirmation into the original 15-minute schedule. N is a mechanical negative control.
for(const s of pairs){
 const used=new Set();
 for(let t=begin;t<until;t+=FIVE){
  const f=shortFrames.get(t)[s],a=sig.get(f.qbar)[s];
  const cp=(k,v,original)=>{
   f.code[k]=v.code[original];f.start[k]=v.start[original];f.type[k]=v.type[original];f.edges[k]=v.edges[original];
  };
  if(t===f.qbar&&a.code.B){
   cp('N',a,'B');
   if(!used.has(a.start.B))cp('R',a,'B');
  }
  if(f.type.L==='continue'){
   const setup=f.start.L,d=f.code.L,src=sig.get(setup)[s];
   assert.equal(t-setup,2*FIVE);assert(!f.code.R&&!used.has(setup));
   assert(src.code.J===d&&src.er<.30&&src.type.J!=='pullback');
   assert.equal(f.anchorATR,src.atr);assert.equal(f.originPrice,src.close);
   for(const time of [setup,setup+FIVE]){
    const bar=x[s].five.get(time);
    assert(d*(bar[d>0?3:2]-f.edges.L)>.25*src.atr&&d*(bar[4]-f.edges.L)>0);
   }
   used.add(setup);cp('R',f,'L');
  }
 }
}
