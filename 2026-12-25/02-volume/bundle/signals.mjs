import assert from 'node:assert/strict';
import {derive,Q,H,from,to,x,cut,bars,FIVE,start,end,pairs,map,cn,blind} from './data.mjs';
export const ids=['A0','A1','A2','A3','B1','B2','B3','B4','B5','B6'];
const ema=arr=>{const v=[arr[0]];for(const a of arr.slice(1))v.push(v.at(-1)+2/21*(a-v.at(-1)));return v};
const hi=a=>Math.max(...a.map(r=>r[2])),lo=a=>Math.min(...a.map(r=>r[3]));
const slope=(bars)=>{const m=ema(bars),c=bars.at(-1);return c>m.at(-1)&&m.at(-1)>m.at(-4)?1:c<m.at(-1)&&m.at(-1)<m.at(-4)?-1:0};
function context(s,h){
 const b=x[s],hours=Array.from({length:100},(_,j)=>b.hour.get(h-(100-j)*H));
 const last=hours.slice(-24),prior=hours.slice(-25);
 const h4=Math.floor(h/(4*H))*4*H;
 const many=Array.from({length:24},(_,j)=>b.hour.get(h4-((23-j)*4+1)*H)[4]);
 assert.equal(hours.at(-1)[0]+H,h);
 const total=last.reduce((n,r,j)=>n+Math.abs(r[4]-prior[j][4]),0);
 const er=total?Math.abs(last.at(-1)[4]-prior[0][4])/total:0;
 return {hours,er,slope1:slope(hours.map(r=>r[4])),slope4:slope(many),
  h24:hi(last),l24:lo(last),h12:hi(last.slice(12)),l12:lo(last.slice(12)),range:hi(last.slice(0,12))-lo(last.slice(0,12))};
}
export const sig=new Map(),counts=Object.fromEntries(ids.map(k=>[k,0])),reasons={};
const pending=map(()=>[null,null]);
let ctx;
for(let t=start;t<end;t+=Q){
 if(t%H===0)ctx=map(s=>context(s,t));
 const candle={};
 for(const s of pairs){
  const b=x[s],r=bars(b,t,Q,32),a=ctx[s];
  const vols=Array.from({length:21},(_,i)=>{const u=t-(21-i)*Q;return [u,[0,1,2].reduce((n,j)=>n+b.v.get(u+j*FIVE)[5],0)]});
  const ind=derive(r,a.hours,vols),z=r.at(-1),p=r.at(-2),v=ind.volumeRatio;
  assert.equal(ind.bar,t);assert(v!=null&&Number.isFinite(v));
  const rate=b.f.findLast(([q])=>q<t)[1];
  const f={s,t,bar:t,close:z[4],atr:ind.atr,trend:ind.trend,er:a.er,v,rate,code:{},start:{},type:{}};
  const put=(id,d,model,setup=t)=>{if(!d)return;assert(Math.abs(d)===1);f.code[id]=d;f.start[id]=setup;f.type[id]=model;
   if(t<to)counts[id]++};
  if(!blind&&t>=Date.parse('2026-12-23T17:30:00+08:00')){const k=ind.reason||'信号';reasons[k]=(reasons[k]||0)+1}
  for(const j of [0,1]){
   const u=pending[s][j];
   if(!u)continue;
   const fail=u.side*(z[4]-u.edge)<0;
   const touch=u.side>0?z[3]<=u.edge:z[2]>=u.edge;
   if(j===0&&touch&&!fail&&z[4]!==u.edge)put('A2',u.side,'retest',u.bar);
   if(j===1&&fail)put('A3',-u.side,'failure',u.bar);
   if(fail||(j===0&&f.code.A2)||t-u.bar>=H)pending[s][j]=null;
  }
  if(ind.side){
   for(const id of ['A0','A1'])put(id,ind.side,ind.entryType);
   for(const j of [0,1])if(!pending[s][j])pending[s][j]=ind;
  }
  const rel=ind.atr/z[4];
  if(rel>=.002&&rel<=.015){
   const prev=r.slice(-21,-1),U=hi(prev),L=lo(prev),up=z[2]>U,dn=z[3]<L;
   const dr=z[4]>U?1:z[4]<L?-1:0;
   if(up!==dn&&dr===0&&z[4]>L&&z[4]<U&&v>=1.5){
    const d=dn?1:-1;
    if(d*(z[4]-z[1])>0)put('B1',d,'sweep');
   }
   const across=(top,bottom)=>z[4]>top&&p[4]<=top?1:z[4]<bottom&&p[4]>=bottom?-1:0;
   const br=across(a.h24,a.l24);
   if(br&&br===a.slope1&&v>=1.5)put('B2',br,'day_break');
   const dir=a.slope1,ma=ema(r.map(x=>x[4]));
   if(dir&&dir===a.slope4&&p[3]<=ma.at(-2)&&p[2]>=ma.at(-2)&&v>=1&&
     dir*(z[4]-ma.at(-1))>0&&dir*(z[4]-(dir>0?p[2]:p[3]))>0)put('B3',dir,'pull');
   if(a.h12-a.l12<a.range*2/3&&v>=1.5)put('B4',across(a.h12,a.l12),'squeeze');
   const id=a.er>=.30?(f.code.B3?'B3':'B2'):a.er<=.20?'B1':'';
   if(id&&f.code[id]){
    put('B5',f.code[id],f.type[id]);
    if(f.code[id]*rate<.0001)put('B6',f.code[id],f.type[id]);
   }
  }
  candle[s]=f;
 }
 sig.set(t,candle);
}
if(!blind)assert.equal(counts.A0,228);
console.log('counts',JSON.stringify(counts),'recent',JSON.stringify(reasons));
