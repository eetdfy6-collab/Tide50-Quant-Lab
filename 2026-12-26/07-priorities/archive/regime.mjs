import {sig,second,rangeTimes} from './events.mjs';
import {x,pairs,M,H,Q,begin,until} from './src/inputs.mjs';
import assert from 'node:assert/strict';
export {sig,second,rangeTimes};
export const names=['A','L','W','PW','T','I','C','B','D','Z','TZ','PZ'];
export function decision(i,d,kind,model){
 const f=sig.get(i.bar)[i.s],b=sig.get(i.bar)[i.s==='BTCUSDT'?'ETHUSDT':'BTCUSDT'];
 const trend=f.er>=.3&&f.dir24===d,align=b.er>=.3&&b.dir24===d,against=f.er>=.3&&f.dir24===-d;
 const ordinary=kind!=='wait'&&kind!=='range';
 const rest=ordinary&&(model==='PW'||model==='PZ'||(['T','D','TZ'].includes(model)&&trend)||model==='I'&&!trend||model==='C'&&trend&&align||model==='B'&&kind==='breakout');
 const reject=ordinary&&model==='D'&&against;
 return {rest,reject,trend,align,regime:trend?'trend':against?'against':'side',er:f.er,dir:f.dir24,peerER:b.er,peerDir:b.dir24};
}
let q=0,paired=0;
for(let t=begin;t<until;t+=Q)for(const s of pairs){
 const i=sig.get(t)[s],b=x[s];
 if(i.code.L){
  for(const k of ['code','start','edges','type'])i[k].LZ=i[k].L;
  i.extras.LZ=i.extras.L;
 }
 if(i.er>=.30)continue;
 const h=t-Q;let sum=0,w=0,u=0;
 for(let j=360;j>=1;j--){
  const r=b.tick.get(h-j*M);assert(r[0]+M<=h&&r[5]>=0);
  sum+=r[4]*r[5];w+=r[5];u+=r[4]**2*r[5];
 }
 if(w<=0)continue;
 const mu=sum/w,sd=Math.sqrt(Math.max(0,u/w-mu*mu)),low=mu-2*sd,high=mu+2*sd;
 const last=b.m.get(h-M)[4];
 if(sd<=0||last<=low||last>=high)continue;
 const open=b.m.get(h)[1],close=b.m.get(t-M)[4];
 assert(close===i.close);
 let bottom=Infinity,top=-Infinity;
 for(let j=0;j<15;j++){
  const r=b.m.get(h+j*M);assert(r[0]+M<=t);bottom=Math.min(bottom,r[3]);top=Math.max(top,r[2]);
 }
 const d=bottom<low&&top<=high&&close>low&&close<mu&&close>open?1:top>high&&bottom>=low&&close<high&&close>mu&&close<open?-1:0;
 if(!d)continue;
 const band={mid:mu,low:mu,high:mu,extreme:d>0?bottom:top,sigma:sd};
 const edge=d>0?low:high;
 for(const id of ['Z','LZ']){
  if(i.code[id])continue;
  i.code[id]=d;i.type[id]='range';i.start[id]=t;i.edges[id]=edge;i.extras[id]={origin:t,reference:close,atr:i.atr,box:band,vwap:true};
  if(id==='Z')q++;else paired++;
 }
}
console.log('PASS band candidates',q,paired);
