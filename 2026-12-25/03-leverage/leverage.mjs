// Isolated local replay. Execute in the experiment directory. Uses no network.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {pathToFileURL,fileURLToPath} from 'node:url';
const home=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(process.argv.slice(2).find(v=>!v.startsWith('--'))||path.join(home,'source'));
const inline=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const bootstrap=fs.readFileSync(path.join(root,'twopos.mjs'),'utf8').split('await import(inline(main));')[0].replace('fileURLToPath(import.meta.url)','fileURLToPath("'+pathToFileURL(path.join(root,'twopos.mjs')).href+'")');
const {main}=await import(inline(bootstrap+'\nexport {main};'));
async function replay(){
 const outdir=OUTPUT_FOLDER;
 const summary=[['leverage','range','sizing','singleFeeBp','singleSlipBp','delayMin','begin','until','signals','closed','wins','winPct','end','endRebate60','endRebate65','ddPct','low','fees','slip','fund','raw','tp','minTake','streak','firstDenied','breach','maxMonth','medianMargin','lowestBuffer']];
 const ledger=[['leverage','range','sizing','singleFeeBp','singleSlipBp','delayMin','signal','symbol','side','kind','open','exit','equityBefore','notional','margin','goal','gross','fees','slip','funding','net','why','other','entryPx','exitPx','qty']];
 const fmt=x=>typeof x==='number'?+x.toFixed(9):x??'';
 const check=(x,y)=>assert(Math.abs(Number(x)-Number(y))<.000005,[x,y].join('/'));
 function patch(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b)}
 let code=patch(sim,'cost=1,delay=1','cost=1,delay=1,lev=30,feeBp=5,slBp=6,dynamic=true');
 code=patch(code,'fee=.0005*cost,sl=.0006*cost','fee=feeBp/10000,sl=slBp/10000');
 code=patch(code,'const budget=scaled?Math.min(500,.01*eq/(dist+.0022)):500;', 'const budget=(dynamic?.05*eq:5)*lev;'.replace('dynamic?.05','dynamic ? .05'));
 code=patch(code,'eq-gross/100<N/100','eq-gross/lev<N/lev');
 code=patch(code,'margin:p.N/100','equityBefore:p.equityBefore,margin:p.N/lev');
 code=patch(code,'const p={s,d,q,N,time:t','const p={s,d,q,N,equityBefore:eq,time:t');
 code=patch(code,"goal:mode==='relative'?N*.008:4","goal:Math.max(4,.8*N/lev)");
 const {simulate:run}=await mod(code);
 const cases=[['full',begin0,cut],['six',begin0,date('12-01')],['latest15',end-15*DAY,end],['incl24',begin0,end],...months,['12',date('12-01'),cut]];
 const constants=fs.readFileSync(path.join(here,'twin-results.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(t=>t.split(','));
 let controls=0;
 for(const lev of [30,100]){
  for(const [name,l,h] of cases)for(const [fee,slip,lag] of [[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]])for(const type of ['equity','fixed']){
   const {trades,stat:a}=run('surge',l,h,'fixed',1,lag,lev,fee,slip,type==='equity');
   const credits=p=>a.breach?null:100+a.net+a.fees*p;
   const mo={},margin=[],tp=[];
   if(lev===100&&type==='fixed'&&fee!==6&&!['latest15','incl24'].includes(name)){
    const v=constants.find(z=>z[0]===({full:'jun-dec',six:'jun-nov'}[name]||name)&&z[1]==='surge'&&z[2]==='fixed'&&+z[3]===fee/5&&+z[4]===lag);
    assert(v);check(v[8],a.n);check(v[9],a.w);check(v[13],a.dd);
    if(v[20])assert(a.breach);else check(v[11],a.net);controls++;
   }
   for(const p of trades){
    const allowed=(type==='equity' ? .05*p.equityBefore:5);
    assert(p.margin<=allowed+1e-7 && p.margin>0);
    check(p.notional,p.margin*lev);check(p.entry*Math.abs(p.q),p.notional);
    check(p.net,p.gross-p.slip-p.fee+p.funding);
    if(p.why==='TP'){assert(p.net>=4&&p.net>=.8*p.margin-1e-8);tp.push(p.net)}
    const u=cn(p.in).slice(0,7);mo[u]=(mo[u]||0)+1;margin.push(p.margin);
    ledger.push([lev,name,type,fee,slip,lag,cn(p.signal),p.s,p.d,p.kind,cn(p.in),cn(p.out),p.equityBefore,p.notional,p.margin,p.goal,p.gross,p.fee,p.slip,p.funding,p.net,p.why,p.other,p.entry,p.exit,p.q]);
   }
   margin.sort((a,b)=>a-b);
   const med=a.n?(margin[Math.floor(a.n/2)]+margin[Math.floor((a.n-1)/2)])/2:null;
   summary.push([lev,name,type,fee,slip,lag,cn(l),cn(h),a.due,a.n,a.w,a.wr,credits(0),credits(.60),credits(.65),a.dd,a.low,a.fees,a.slip,a.funding,a.raw,a.tps,a.minTake,a.streak,a.firstDenied,a.breach?.at,Math.max(0,...Object.values(mo)),med,a.minHead]);
   if(type==='equity'&&lag===1&&fee===5)console.log(lev,name,a.n,a.w,credits(0),a.dd,a.breach?.at||'-')
  }
  console.log('PASS leverage',lev,summary.length-1);
 }
 assert.equal(controls,27);assert.equal(summary.length,221);
 for(const [file,lines] of [['leverage.csv',summary],['fills.csv',ledger]]){
  const text='\ufeff'+lines.map(z=>{assert.equal(z.length,lines[0].length);return z.map(fmt).join(',')}).join('\r\n')+'\r\n';
  const dst=path.join(outdir,file);
  if(process.argv.includes('--save')&&!fs.existsSync(dst))fs.writeFileSync(dst,text,{flag:'wx'});
  assert.equal(digest(fs.readFileSync(dst)),digest(text));
 }
 console.log('PASS',summary.length-1,'scenarios',ledger.length-1,'rows',controls,'controls');
}
const init=main.split('const {simulate}=await mod(sim);')[0];
const src=init+'\n'+replay.toString().replace('OUTPUT_FOLDER',JSON.stringify(home).replaceAll('$','$$$$'))+'\nawait replay();';
process.argv=[process.argv[0],process.argv[1],path.join(root,'bundle'),...process.argv.slice(2).filter(z=>z.startsWith('--'))];
await import(inline(src));
