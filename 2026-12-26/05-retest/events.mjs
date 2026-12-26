import assert from 'node:assert/strict';
import {x,pairs,M,H,Q,FIVE,begin,until} from './src/inputs.mjs';
import {sig} from './src/confirm.mjs';
export {sig};
export const second=new Map(),rangeTimes=new Set(),trace=[];
export const modes={A:'B',C:'C',L:'L',H:'H',LP:'LP',R:'R2',V:'V2',LR:'LR',LV:'LV',J:'JX',K:'KX',JR:'JR',B4:'B4'};
const ids=['R2','V2','LR','LV','JX','KX','JR','B4'];
const keys=['code','start','edges','type'];
const arm=['R2','V2','LR','LV','JR'];
function aligned(t,s,d){
 const end=Math.floor(t/(4*H))*4*H,arr=[];
 for(let j=23;j>=0;j--){
  const u=end-j*4*H-H,b=x[s].hour.get(u);
  assert(b&&b[0]+H<=t);arr.push(b[4]);
 }
 const line=[arr[0]];
 for(const c of arr.slice(1))line.push(line.at(-1)+(c-line.at(-1))*2/21);
 return d*(arr.at(-1)-line.at(-1))>0&&d*(line.at(-1)-line.at(-4))>0;
}
for(const s of pairs){
 let p=null;
 const record=(why,t)=>{trace.push({s,origin:p.origin,d:p.d,resolved:t,reason:why,first:p.bounce||null,edge:p.edge,atr:p.atr,ratio:p.ratio??null});p=null};
 for(let t=begin;t<until;t+=FIVE){
  const bar=Math.floor(t/Q)*Q,f=sig.get(bar)[s],b=x[s].five.get(t-FIVE);
  assert(b[0]+FIVE===t&&bar<=t);
  if(p){
   const d=p.d,dist=d*(b[4]-p.edge),tip=d*(b[d>0?3:2]-p.edge);
   if(t>p.origin+H)record('expired',t);
   else if(tip<=-.25*p.atr)record('hard',t);
   else if(dist<=0)record('out',t);
   else if(d*(b[d>0?2:3]-p.box.mid)>=0)record('mid',t);
   else if(f.er>=.30)record('trend',t);
   else if(!p.bounce&&dist>=.5*p.atr)p.bounce=t;
   else if(p.bounce&&t>p.bounce&&tip<=.25*p.atr&&dist>=.25*p.atr&&d*(b[4]-b[1])>0){
    const vol=x[s].v.get(t-FIVE)[5];p.ratio=p.vol>0?3*vol/p.vol:null;
    const c={s,bar:t,close:b[4],atr:p.atr,trend:f.trend,er:f.er,rate:f.rate,v:f.v,box:p.box,retest:true,firstBounce:p.bounce,ratio:p.ratio,quiet:p.ratio!==null&&p.ratio<1,extras:{},code:{},type:{},start:{},edges:{}};
    for(const id of arm){
     c.code[id]=d;c.type[id]='range';c.start[id]=p.origin;c.edges[id]=p.edge;
     c.extras[id]={origin:p.origin,reference:p.close,atr:p.atr,box:p.box};
    }
    assert(p.origin<p.bounce&&p.bounce<t&&p.origin+H>=t);
    if(!second.has(t))second.set(t,[]);
    second.get(t).push(c);rangeTimes.add(bar);
    record(c.quiet?'quiet':'normal',t);
   }
   if(p&&t===p.origin+H)record('expired',t);
  }
  if(t!==bar)continue;
  for(const id of ids){
   for(const k of keys)delete f[k][id];delete f.extras[id];
   if(id==='R2'||id==='V2'||!f.code.L)continue;
   if(id==='B4'&&!(s==='BTCUSDT'&&f.code.L<0)&&!aligned(t,s,f.code.L))continue;
   for(const k of keys)f[k][id]=f[k].L;
   f.extras[id]=f.extras.L;
  }
  if(!p&&f.code.S){
   const vol=[1,2,3].reduce((n,j)=>n+x[s].v.get(t-j*FIVE)[5],0);
   p={origin:t,close:f.close,d:f.code.S,edge:f.edges.S,atr:f.atr,box:f.box,vol};
   assert(f.er<.30&&p.box.crossed&&p.atr>0&&vol>=0);
  }
 }
 if(p)record('end',until);
}
console.log('SETUPS',trace.length,'confirmed',trace.filter(v=>['normal','quiet'].includes(v.reason)).length);
