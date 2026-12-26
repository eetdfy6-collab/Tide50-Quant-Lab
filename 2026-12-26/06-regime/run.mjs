import assert from 'node:assert/strict';
import {simulate} from './src/engine.mjs';
import {names} from './regime.mjs';
import {cn,x,begin,until,group as g,M,H,Q,DAY,lots} from './src/inputs.mjs';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const save=process.argv.includes('--save'),check=process.argv.includes('--windows-only');
function put(n,d){
 const f='out/'+g+'-'+n;
 if(save&&!fs.existsSync(f)){fs.mkdirSync('out',{recursive:true});fs.writeFileSync(f,d,{flag:'wx'})}
 assert(fs.readFileSync(f).equals(Buffer.from(d)),n);
}
function csv(n,a){
 const h=Object.keys(a[0]),v=x=>typeof x==='number'?+x.toFixed(9):x??'';
 put(n+'.csv','\ufeff'+[h.join(','),...a.map(r=>h.map(k=>v(r[k])).join(','))].join('\r\n')+'\r\n');
}
const read=n=>{
 const rows=fs.readFileSync('prior/out/'+n+'.csv','utf8').trim().split(/\r?\n/).map(s=>s.split(',')),keys=rows.shift();
 return rows.map(r=>Object.fromEntries(keys.map((k,j)=>[k,r[j]])));
};
const costs={base:[1,1,'tick'],double:[2,1,'tick'],strict:[1,1,'strict'],late:[1,3,'tick'],noBTC:[1,1,'tick'],clip:[1,1,'tick']};
const old=g==='joined',ref=new Map(),prior=new Map();
if(old){
 for(const r of read('joined-stats'))ref.set(r.key,r);
 for(const r of read('joined-orders')){if(!prior.has(r.key))prior.set(r.key,[]);prior.get(r.key).push(r)}
}
function run(n,m,l,h){
 const [multiple,delay,rule]=costs[m],id=n==='A'?'B':n==='Z'?'Z':['PZ','TZ'].includes(n)?'LZ':'L';
 return simulate(id,l,h,100,multiple*5,multiple*6,delay,{model:n,turn:!['A','L'].includes(n),withoutShort:m==='noBTC',clip:m==='clip',rule,maker:multiple*2});
}
function eq(v,w){assert(Math.abs(v-w)<1e-6,[v,w].join(' '))}
const rows=[],entries=[],days={},limits=[],periods=[['all',begin,until]];
if(g==='full')for(let l=begin;l<until;){
 const h=l+new Date(Date.UTC(+cn(l).slice(0,4),+cn(l).slice(5,7),0)).getUTCDate()*DAY;
 if(h<=until)periods.push([cn(l).slice(0,7),l,h]);l=h;
}
let matched=0,trials=0;
if(!check){
 for(const [period,l,h] of periods)for(const mode of period==='all'?Object.keys(costs):['base','double'])for(const n of names){
  const {stat:r,trades:a,placed,dayEq,counts,outOfTape}=run(n,mode,l,h);
  const k=[g,period,n,mode].join('_'),special=['A','L','W','PW'].includes(n);
  assert(!r.breach&&r.minHead>0&&r.lev===100,JSON.stringify([k,r.breach]));
  if(old&&special&&ref.has(k)){
   const z=ref.get(k),p=prior.get(k)||[];eq(z.net,r.net);eq(z.dd,r.dd);eq(z.low,r.low);eq(z.trades,r.n);eq(z.wins,r.w);
   assert.equal(a.length,p.length);trials++;
   for(const [j,v] of a.entries()){
    const b=p[j];
    assert(v.s===b.s&&v.d===+b.d&&v.why===b.reason&&v.in===+b.in&&v.out===+b.out);
    eq(v.net,b.net);eq(v.entry,b.entry);eq(v.exit,b.exit);matched++;
   }
  }else if(old&&special&&['base','double','late','noBTC'].includes(mode))throw Error(k);
  if(period==='all'){
   days[k]=dayEq;
   for(const p of placed.values())limits.push({key:k,s:p.s,d:p.d,type:p.kind,signal:cn(p.signal),from:cn(p.first),to:cn(p.last),limit:p.limit,tries:p.tries,best:p.maxPen,fill:p.fill===null?'':cn(p.fill)});
  }
  for(const p of a){
   const {s,d,state:j,signal:t}=p;
   assert(l<=p.setup&&p.setup<=p.origin&&p.origin<=t&&t+costs[mode][1]*M<=p.in&&p.in<=p.out&&p.out<=h);
   assert(p.margin<=p.before*.05+1e-7&&p.before*.05-p.margin<lots[s].step*p.entry/100+1e-6);
   eq(p.margin*100,p.notional);eq(p.goal,Math.max(4,.8*p.margin));eq(p.net,p.gross-p.fee-p.slip+p.funding);
   if(p.why==='TP')assert(p.net>=p.goal);
   if(mode==='noBTC')assert(s!=='BTCUSDT'||d>0);
   assert(j.rest===p.passive&&!j.reject);
   if(p.kind==='range'){
    assert(['Z','PZ','TZ'].includes(n)&&j.er<.3&&p.expected>=p.goal&&p.box.sigma>0);
    assert(d*(p.stop-p.box.extreme)<0&&d*(p.take-p.box.mid)>=-1e-7&&d*(p.entry-p.stop)>0&&d*(p.entry-p.edge)>0&&d*(p.entry-p.box.mid)<0);
   }
   if(p.kind!=='wait'&&!['A','L'].includes(n)){
    const r=x[s].m.get(p.in-M);assert(d*(r[4]-r[1])>0&&p.in<t+5*M);
   }
   if(p.passive){
    const z=x[s].tick.get(p.in);assert(d*(z[1]-p.entry)>=lots[s].tick-1e-7&&z[5]>0);
    assert(d*(p.entry-z[d>0?3:2])+1e-8>=(mode==='strict'?Math.max(lots[s].tick,p.entry*.0005):lots[s].tick));
    assert(d*(p.entry/p.ref-1)<=-.0022+1e-8);
   }
   const hr=Math.floor(t/H)*H;
   const cl=Array.from({length:25},(_,i)=>x[s].hour.get(hr-(25-i)*H)[4]),walk=cl.slice(1).reduce((v,c,i)=>v+Math.abs(c-cl[i]),0);
   eq(walk?Math.abs(cl[24]-cl[0])/walk:0,j.er);eq(Math.sign(cl[24]-cl[0]),j.dir);
   entries.push({key:k,s,d,type:p.kind,setup:cn(p.setup),origin:cn(p.origin),signal:cn(t),opened:cn(p.in),closed:cn(p.out),in:p.in,out:p.out,reason:p.why,regime:j.regime,er:j.er,dir:j.dir,peerER:j.peerER,peerDir:j.peerDir,maker:+p.passive,equity:p.before,margin:p.margin,N:p.notional,entry:p.entry,q:p.q,stop:p.stop,take:p.take,exit:p.exit,goal:p.goal,gross:p.gross,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,other:p.other,mid:p.kind==='range'?p.box.mid:'',sigma:p.kind==='range'?p.box.sigma:''});
  }
  const pass=a.filter(v=>v.passive),btc=a.filter(v=>v.d<0&&v.s==='BTCUSDT'),zs=a.filter(v=>v.kind==='range'),sum=v=>v.reduce((r,j)=>r+j.net,0);
  assert([...placed.values()].filter(z=>z.fill!==null).length===pass.length);
  rows.push({key:k,g,period,n,mode,start:cn(l),end:cn(h),trades:r.n,w:r.w,wr:r.wr,net:r.net,cash:100+r.net,dd:r.dd,low:r.low,avg:r.avg,gross:r.raw,fees:r.fees,slip:r.slip,fund:r.funding,reb60:100+r.net+.6*r.fees,reb65:100+r.net+.65*r.fees,held:r.held,streak:r.streak,same:r.collisions,tp:r.tps,minTP:r.minTake,requests:placed.size,maker:pass.length,bN:btc.length,bNet:sum(btc),zN:zs.length,zNet:sum(zs),outOfTape,minHead:r.minHead,rejectGoal:counts.goal||0,rejectRoom:counts.room||0,considered:Object.values(counts).reduce((s,v)=>s+v,0)});
  if(period==='all'&&mode==='base')console.log(g,n,r.n,r.w,(r.net+100).toFixed(2),r.dd.toFixed(2),pass.length,zs.length,sum(zs).toFixed(2));
 }
 csv('stats',rows);csv('orders',entries);csv('limits',limits);put('daily.json',JSON.stringify(days)+'\n');
 console.log('PASS groups',g,rows.length,entries.length,limits.length,'match',trials,matched);
}
if(g==='full'&&!process.argv.includes('--core')){
 const a=[],windows=names.filter(n=>!['L','A','Z'].includes(n));
 for(const n of windows){
  for(const mode of ['base','double'])for(let l=begin;l+30*DAY<=until;l+=DAY){
   const {stat:r}=run(n,mode,l,l+30*DAY);assert(!r.breach&&r.minHead>0);
   a.push({n,mode,from:cn(l),until:cn(l+30*DAY),count:r.n,w:r.w,net:r.net,cash:r.net+100,low:r.low,dd:r.dd});
  }
  console.log('PASS 30D',n,a.length);
 }
 csv('windows',a);
}
