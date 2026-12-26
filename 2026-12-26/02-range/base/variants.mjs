import assert from 'node:assert/strict';
import {sig} from './reference.mjs';
import {x,begin,until,Q,FIVE,H,pairs} from './inputs.mjs';
export {sig};
export const plans={A:'B',B:'J',C:'K',D:'L',E:'P',F:'B'};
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
