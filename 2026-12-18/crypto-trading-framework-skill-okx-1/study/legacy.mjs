import {map,market,signals,read,write,assert,H,M,FIVE,DAY,rules,pairs,end,fs} from './common.mjs';
import {createPaper} from './src/okx.mjs';
const x=map(s=>market(s,false)),out=[];
const engines={};
for(const f of ['before-150','before-continuous']){
 let s=fs.readFileSync('src/'+f+'.mjs','utf8');
 assert(s.includes('SL=.0006,F=.0005'));
 fs.writeFileSync('src/'+f+'-double.mjs',s.replace('SL=.0006,F=.0005','SL=.0012,F=.001'));
 for(const cost of [1,2])engines[f+cost]=await import('./src/'+f+(cost===1?'':'-double')+'.mjs');
}
for(let seg=1;seg<=4;seg++){
 const start=end-(5-seg)*15*DAY,hi=start+15*DAY;
 const versions=Object.entries(engines).map(([v,g])=>({v,g,d:{...createPaper(),start,end:hi,last:start-1},active:[0,0]}));
 const fees=new Map();
 for(const s of pairs)for(const [t,r] of x[s].f)if(t>=start&&t<hi){if(!fees.has(t))fees.set(t,[]);fees.get(t).push([s,t,r,x[s].hour.get(t-H)[4]])}
 let inds;
 for(let t=start;t<hi;t+=M){
  const prices=map(s=>x[s].m.get(t)[1]);
  if(t%FIVE===0)inds=map(s=>{const i=signals(x[s],t);return {breakout:i.old,base:i.base}});
  for(const {v,g,d,active} of versions){
   if(fees.has(t))for(const args of fees.get(t))g.settle(d,...args);
   for(const [j,a] of Object.values(d.accounts).entries()){
    if(t%FIVE===0||fees.has(t)||Object.keys(a.positions).length||Object.values(a.status).includes('价格偏离'))g.cycle(a,t,inds,prices,rules,start);
    active[j]+=Number(Object.keys(a.positions).length>0);
   }
  }
 }
 for(const {v,g,d,active} of versions){
  d.last=hi-M;d.quotes=map(s=>({price:x[s].m.get(hi-M)[4]}));g.finish(d,hi,'期末');
  for(const [j,a] of Object.values(d.accounts).entries()){
   assert(Math.abs(a.eq-50-a.ledger.reduce((n,r)=>n+(r[7]||0),0))<1e-6);
   out.push({v,seg,k:a.kind,n:a.closed,w:a.wins,pnl:a.eq-50,dd:100*a.dd,exp:active[j]/216,locked:a.locked});
  }
 }
}
write('legacy.json',out);console.log('legacy ok',out.length)
