import assert from 'node:assert/strict';
import {sig} from './reference.mjs';
import {x,bars,cn,Q,begin,until,pairs} from './inputs.mjs';
export {sig};
let touch=0,sweep=0,eligible=0;
for(const s of pairs)for(let t=begin;t<until;t+=Q){
 const f=sig.get(t)[s];
 const add=(id,d,origin,type,edge)=>{
  assert(!f.code[id]&&origin<=t&&edge>0);f.code[id]=d;f.start[id]=origin;f.type[id]=type;f.edges[id]=edge;
 };
 if(f.code.B)for(const id of ['AT','AS'])add(id,f.code.B,f.start.B,f.type.B,f.edges.B);
 if(f.er>=.30)continue;
 eligible++;
 const rows=bars(x[s],t,Q,25),last=rows.at(-1),prev=rows.at(-2),band=rows.slice(0,-1);
 assert(rows.length===25&&band.at(-1)[0]+Q===last[0]&&last[0]+Q===t&&last[4]===f.close);
 const top=Math.max(...band.map(r=>r[2])),bottom=Math.min(...band.map(r=>r[3])),w=top-bottom,mid=(top+bottom)/2;
 if(!(w>0))continue;
 const low=bottom+.15*w,high=top-.15*w;
 const down=last[3]<=low,up=last[2]>=high;
 if(down===up||f.close<=bottom||f.close>=top)continue;
 const d=down&&prev[4]>low&&f.close<mid?1:up&&prev[4]<high&&f.close>mid?-1:0;
 if(!d)continue;
 const crossed=d===1?last[3]<bottom:last[2]>top;
 f.box={bottom,top,low,high,mid,crossed,extreme:d>0?last[3]:last[2]};
 touch++;if(crossed)sweep++;
 for(const id of ['T','AT','S','AS','X','Y']){
  if(f.code[id]||(!crossed&&['S','AS','Y'].includes(id)))continue;
  add(id,d,t,'range',d>0?bottom:top);
 }
}
console.log('PRICE',cn(begin),cn(until),eligible,touch,sweep);
