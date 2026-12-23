import {pathToFileURL} from 'node:url';import fs from 'node:fs';import assert from 'node:assert/strict';
const root=process.argv[2],study=process.argv[3];
const file=(d,s)=>pathToFileURL(d+'/'+s);
const {derive,SPAN}=await import('./candidate.mjs');
const one=await import(file(root,'engine.mjs'));
const trail=await import('./trailing.mjs');
function doubled(f){return import('data:text/javascript;base64,'+Buffer.from(fs.readFileSync(f,'utf8').replaceAll('./rules.mjs',file(root,'rules.mjs').href).replace('SL=.0006,F=.0005','SL=.0012,F=.001')).toString('base64'))}
const two=await doubled(file(root,'engine.mjs')),trail2=await doubled(new URL('./trailing.mjs',import.meta.url));
const trades=[];const stage=process.argv[4],options=process.argv.slice(5);
const {createPaper}=await import(file(root,'okx.mjs'));
process.chdir(study);
const {map,pairs,market,bars,rules,end,H,DAY,M,FIVE,signals,feat}=await import(file(study,'common.mjs'));
const x=map(s=>market(s,false)),out=[];
if(stage==='test')for(const s of pairs){
 const tail=market(s,true);
 for(const k of ['five','hour','m','v'])for(const [t,r] of tail[k])if(t>=end)x[s][k].set(t,r);
}

for(const j of (stage==='test'?[3,4,5]:[1,2])){
 const lo=end-(5-j)*15*DAY,hi=lo+(j===5?5:15)*DAY;
 const variants=options.flatMap(rule=>(['D','E'].includes(rule)?[trail,trail2]:[one,two]).map(g=>{
 const d=createPaper();Object.assign(d,{switchAt:lo,start:lo,last:lo-1,end:hi});
 return {rule,d,g,ex:{long:0,short:0}}}));
 const rates=new Map();
 for(const s of pairs)for(const [t,r] of x[s].f)if(t>=lo&&t<hi){if(!rates.has(t))rates.set(t,[]);rates.get(t).push([s,t,r,x[s].hour.get(t-H)[4]])}
 for(const v of variants) v.d.latest=map(s=>{const [t,rate]=x[s].f.findLast(z=>z[0]<lo);return {t,rate}});
 for(let t=lo;t<hi;t+=M){
  const px=map(s=>x[s].m.get(t)[1]);
  if(t%SPAN===0){
   const inputs=map(s=>{
    const b=x[s],h=Math.floor(t/H)*H;
    const vols=Array.from({length:21},(_,n)=>{const a=t-(21-n)*SPAN;return [a,[0,1,2].reduce((sum,i)=>sum+b.v.get(a+i*FIVE)[5],0)]});
    const rows=bars(b,t,SPAN,32),hrs=Array.from({length:100},(_,i)=>b.hour.get(h-(100-i)*H));
    const out=Object.fromEntries(options.map(opt=>[opt,derive(rows,hrs,vols,opt)]));
    assert.equal(out.A.side,one.signals(rows,hrs,vols).side);
    return out;
   });
   for(const v of variants)v.inds=map(s=>inputs[s][v.rule]);
  }
  for(const v of variants){
   const {d,g}=v;
   for(const args of rates.get(t)||[]){g.settle(d,...args);d.latest[args[0]]={t:args[1],rate:args[2]}}
   g.cycle(d,t,v.inds,px,rules);
   for(const [k,a] of Object.entries(d.accounts)){
    if(Object.keys(a.positions).length)v.ex[k]++;
    for(const [s,p] of Object.entries(a.positions)){assert.equal(Math.sign(p.qty),g.direction[k]);assert(!d.accounts[k==='long'?'short':'long'].positions[s]);}
   }
  }
 }
 for(const {g,d,rule,ex} of variants){
  d.last=hi-M;d.quotes=map(s=>({price:x[s].m.get(hi-M)[4]}));g.finish(d,hi,'end');
  for(const [k,a] of Object.entries(d.accounts)){
   assert(Math.abs(a.eq-50-a.ledger.reduce((n,r)=>n+(r[7]||0),0))<1e-7);
   const pending=new Map();
   for(const row of a.ledger){
    const [t,s,act,q,px,fee,fd,net,why]=row;
    if(net==null){assert(!pending.has(s));pending.set(s,row);continue}
    const entry=pending.get(s);pending.delete(s);const cost=g===one||g===trail?1:2;
    const slip=0.0006*cost;
    const slippage=Math.abs(q)*slip*(entry[4]/(1+Math.sign(q)*slip)+px/(1-Math.sign(q)*slip));
    assert(Math.abs(q*(px-entry[4])-fee-entry[5]+fd-net)<1e-7)
    trades.push({j,k,rule,cost,s,open:entry[0],close:t,entry:entry[4],exit:px,qty:q,vr:entry[14],kind:entry[8].includes('首次回踩')?'回踩':'突破',why,fees:entry[5]+fee,slippage,fd,net});
   }
   assert(!pending.size);
   out.push({j,k,rule,cost:g===one||g===trail?1:2,n:a.closed,w:a.wins,pnl:a.eq-50,dd:a.dd,fees:a.fees,funding:a.funding,exp:ex[k]*M/(hi-lo),pull:a.ledger.filter(r=>r[8].includes("首次回踩")).length});
  }
 }
 console.log('window verified',j);
}
const saved=JSON.parse(fs.readFileSync(new URL('./'+stage+'.json',import.meta.url),'utf8')).filter(x=>options.includes(x.rule));
assert.deepEqual(out,saved);
fs.writeFileSync(new URL('./'+stage+'-trades.json',import.meta.url),JSON.stringify(trades));
console.log("Matched original totals",trades.length);
