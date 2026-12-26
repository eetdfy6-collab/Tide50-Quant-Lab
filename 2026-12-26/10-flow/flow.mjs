import fs from 'node:fs';
import assert from 'node:assert/strict';
import {signals} from './lab/wave.mjs';
import {M,Q,H,FIVE,x,cn,pairs,begin,until} from './lab/src/inputs.mjs';
export {M,Q,H,FIVE,x,cn,pairs,begin,until,signals};
export const hold=process.argv.includes('--hold'),seven=Date.parse('2026-12-24T21:00:00+08:00');
export const sweep=new Map(),raw=new Map(),checks=[],data={},features=[],candidates=new Map();
export const intervals={'1H':60,'5m':5,'15m':15,'30m':30,'4H':240,'1D':1440};
export const times=new Map();
export const add=(a,k,v)=>{if(!a.has(k))a.set(k,[]);a.get(k).push(v)};
export const key=(s,t)=>s+'/'+t;
for(const [bar,rows] of signals)for(const c of rows){
 if(c.ratio<1)continue;
 add(raw,bar,c);candidates.set(key(c.s,c.bar),c);
 if(c.box.crossed)add(sweep,bar,c)
}
const entries=(s,n,p)=>JSON.parse(fs.readFileSync('public/'+s.slice(0,3)+'-'+n+'-'+p+'.series')).map(r=>r.map(Number));
function getdata(p,s){
 const step=intervals[p]*M,flow=entries(s,'flow',p),oi=entries(s,'oi',p),map=new Map();
 assert(flow.length===oi.length);
 if(flow[0][0]!==oi[0][0]){
  checks.push({p,s,start:cn(flow[0][0]),stop:cn(flow.at(-1)[0]+step),count:flow.length,oiFirst:cn(oi[0][0]),exact:0,bad:0,maxDiff:null,maxPct:null,crossOi:0,oiDiff:0,oiMaxPct:null,status:'clock'});return null
 }
 const fine=new Map(entries(s,'oi','5m').map(([t,v])=>[t+FIVE,v]));
 let exact=0,bad=0,maxDiff=0,maxPct=0,crossOi=0,oiDiff=0,oiMaxPct=0;
 for(let j=0;j<flow.length;j++){
  const [t,sell,buy]=flow[j],end=t+step,amount=oi[j][1];
  assert(t===oi[j][0]&&t%step===0&&(!j||t===flow[j-1][0]+step)&&amount>0&&buy>=0&&sell>=0&&end<=until);
  let vol=0;
  for(let u=t;u<end;u+=FIVE)vol+=x[s].v.get(u)[5];
  const diff=Math.abs(vol-sell-buy),frac=diff/Math.max(vol,1)*100;
  if(fine.has(end)){
   crossOi++;const dist=Math.abs(fine.get(end)-amount);
   oiDiff+=+(dist>1e-6);oiMaxPct=Math.max(oiMaxPct,100*dist/amount);
  }
  maxDiff=Math.max(maxDiff,diff);maxPct=Math.max(maxPct,frac);
  if(diff<1e-5)exact++;
  if(frac>.1)bad++;
  map.set(end,{t,end,buy,sell,net:buy-sell,oi:amount,o:x[s].m.get(t)[1],c:x[s].m.get(end-M)[4],vol,frac})
 }
 checks.push({p,s,start:cn(flow[0][0]),stop:cn(flow.at(-1)[0]+step),count:flow.length,oiFirst:cn(oi[0][0]),exact,bad,maxDiff,maxPct,crossOi,oiDiff,oiMaxPct,status:'ok'});
 return map
}
if(!hold)for(const [p,mins] of Object.entries(intervals)){
 const inputs=Object.fromEntries(pairs.map(s=>[s,getdata(p,s)]));if(!pairs.every(s=>inputs[s]))continue;
 const step=mins*M;
 const start=Math.max(...pairs.map(s=>inputs[s].keys().next().value))+3*step;
 const stop=Math.min(until,...pairs.map(s=>[...inputs[s].keys()].at(-1)+step));
 times.set(p,{start,stop,step});
 data[p]=inputs
}
export function inspect(p,s,t,d,lag=0){
 const step=times.get(p).step;
 const end=Math.floor(t/step)*step-lag*step;
 const a=data[p][s],cur=a.get(end),prev=a.get(end-step),first=a.get(end-2*step);
 if(!cur||!prev||!first)return null;
 assert(end<=t&&cur.end===end&&cur.t+step===end);
 const ok=Math.max(cur.frac,prev.frac,first.frac)<=.1;
 const delta=d*cur.net,chg=100*(cur.oi/prev.oi-1),A=delta<0&&d*(cur.c-cur.o)>0,O=cur.oi<prev.oi;
 const z=d*(cur.net+prev.net+first.net),G=z<Math.min(0,d*first.net,d*(first.net+prev.net))&&d*cur.c>=Math.min(d*first.c,d*prev.c);
 return {end,closed:cn(end),ok:+ok,buy:cur.buy,sell:cur.sell,delta:cur.net,cvd:cur.net+prev.net+first.net,oi:cur.oi,chg,dirMove:d*(cur.c/cur.o-1)*100,volGap:cur.frac,
 F:+(delta>0),A:+A,G:+G,O:+O,I:+(chg>0),J:+(A&&O),T:+(delta>0&&chg>0)}
}
export const modes=['V','F','A','G','O','I','J','S','SJ'];
export const filter={};
if(!hold)for(const [p,{start,stop}] of times){
 filter[p]=[];
 for(const lag of [0,1]){
  const picks=Object.fromEntries(modes.map(n=>[n,new Map()]));
  for(const [bar,list] of raw){
   if(bar+Q<=start||bar>=stop)continue;
   for(const c of list){
    if(c.bar<start||c.bar>=stop)continue;
    const v=inspect(p,c.s,c.bar,c.code.L,lag);
    assert(v);
    const row={p,lag,s:c.s,t:c.bar,stamp:cn(c.bar),d:c.code.L,ratio:c.ratio,S:+c.box.crossed,...v,SJ:+(c.box.crossed&&v.J)};
    features.push(row);
    for(const n of modes)if(n==='V'||n==='S'&&row.S||v.ok&&row[n])add(picks[n],bar,c)
   }
  }
  filter[p].push(picks)
 }
}
console.log('PASS input checks',JSON.stringify(checks.map(r=>[r.p,r.s,r.count,r.exact,r.bad,r.maxPct?.toFixed(4)])));
