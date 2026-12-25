// Addendum. Run with the offline bundle, defaulting to the current folder if no argument is given.
// Usage: node continuous.mjs <extracted-bundle-dir> [--save]
import path from 'node:path';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const here=path.dirname(fileURLToPath(import.meta.url));
const args=process.argv.slice(2).filter(x=>!x.startsWith('--'));
const root=path.resolve(args[0]||here);
process.chdir(root);
const read=name=>fs.readFileSync(path.join(root,name),'utf8').replace(/^\uFEFF/,'');
const digest=str=>createHash('sha256').update(str).digest('hex');
const manifest=read('SHA256SUMS');
for(const r of manifest.trim().split(/\r?\n/)){
 const [h,f]=r.split('  ');
 assert(!path.isAbsolute(f)&&!f.split(/[\\/]/).includes('..'));
 assert.equal(digest(fs.readFileSync(f)),h,f)
}
process.env.TIDE_BARS=path.resolve('inputs/wave100');
process.env.TIDE_CODE=path.resolve('inputs/code');
const abs=n=>pathToFileURL(path.join(root,n)).href;
const mod=s=>import('data:text/javascript;base64,'+Buffer.from(s).toString('base64'));
function rep(s,old,n){assert.equal(s.split(old).length,2,old);return s.replace(old,n)}
const head=read('starttest.mjs').split('const {simulate}=await import(inline(e));')[0].replace("from './data.mjs'","from '"+abs('data.mjs')+"'").replace("from './signals.mjs'","from '"+abs('signals.mjs')+"'");
const {e,begin0}=await mod(head+'\nexport {e,begin0};');
const {from,end,to,cn,DAY}=await import(abs('data.mjs'));
const cmps=read('size-compare.csv').trim().split(/\r?\n/).slice(1).map(z=>z.split(','));
const stats=[...['waitjune','waithistory'].flatMap(label=>read('results/'+label+'-stats.csv').trim().split(/\r?\n/).slice(1).map(line=>line.split(',')))];
const summary=[['run','signal','size','fee_bp','slip_bp','delay_min','start_cn','end_cn','closed','wins','win_pct','net','end0','end60','end65','dd_pct','lowest','headroom','fees','slip','fund','TP_count','minTP','long_net','short_net','second_n','second_net','same_dir','max_losing_run','first_denied','breach','last_close','first_sub5','realized_excl_dec','dec_realized','time_pct','raw_price_pnl']];
const ledger=[['run','symbol','side','signal','entry','exit','notional','margin','raw_pnl','fees','slip','fund','net','second','reason','end_cash','est_best']];
const fmt=v=>typeof v==='number'?Number(v.toFixed(8)):v??'';
let tests=0;
function eq(v,x){assert(Math.abs(v-(+x))<1e-5,[v,x].join(','))}
const conf=[['base',5,6,1],['late',5,6,3],['double',10,12,1],['fee6',6,6,1],['fee6sl12',6,12,1]];
const modes=['fixed','one','ethFirst','equity','risk2','risk'];
const ids=['C0','C1','C3'];
const jobs=new Map();
for(const [run,F,S,delay] of conf)for(const mode of modes){
 const eth=mode==='ethFirst';
 const key=[F,S,eth].join('-');
 if(!jobs.has(key)){
  let code=rep(e,"fee=.0005*cost,sl=.0006*cost,cap=mode==='risk'?1:2","fee="+F+"/10000,sl="+S+"/10000,cap=(mode==='risk'||mode==='one'||mode==='ethFirst')?1:2");
  if(eth)code=rep(code,'  for(const s of pairs){\n   if(!offers.has(s))continue;','  for(const s of [...pairs].reverse()){\n   if(!offers.has(s))continue;');
  jobs.set(key,(await mod(code)).simulate);
 }
 const sim=jobs.get(key);
 for(const id of ids){
  if(run==='base'||run==='double'){
   const m=cmps.find(r=>r[0]===id&&r[1]===mode&&+r[2]===(run==='base'?1:2));
   if(m)for(const [a,b,j] of [[begin0,from,3],[from,to,6]]){
    const r=sim(id,a,b,mode,1,delay).stat;
    if(m[j]){assert(!r.breach);eq(100+r.net,m[j])}else assert(r.breach);
    eq(r.dd,m[j+1]);eq(r.n,m[j+2]);tests++;
   }
   if(run==='base'&&mode==='one')for (const [t,u,label] of [[begin0,from,'06'],[from,to,'all']]){
    const z=stats.find(r=>r[0]===label+'_'+id+'_one_1_1');
    const r=sim(id,t,u,mode,1,delay).stat;
    eq(r.n,z[10]);eq(r.dd,z[20]);if(!r.breach)eq(r.net,z[17]);tests++;
   }
  }
  const name=[id,mode,run].join('_');
  const {stat:r,trades}=sim(id,begin0,end,mode,1,delay);
  const bal=pct=>r.breach?null:100+r.net+r.fees*pct;
  let cash=100,sub5='',extra=0,addon=0,prior=0,dec=0,l=0,s=0;
  for(const p of trades){
   cash+=p.net;
   if(cash<5&&!sub5)sub5=cn(p.out);
   if(p.other){extra++;addon+=p.net}
   if(p.d>0)l+=p.net;else s+=p.net;
   if(cn(p.out).slice(0,7)==='2026-12')dec+=p.net;else prior+=p.net;
   eq(p.net,p.gross-p.fee-p.slip+p.funding);
   if(p.why==='TP')assert(p.net>=4-1e-8&&p.net>=p.margin*.8-1e-8);
   assert(p.in>p.signal && p.out>=p.in);
   ledger.push([name,p.s,p.d,cn(p.signal),cn(p.in),cn(p.out),p.notional,p.margin,p.gross,p.fee,p.slip,p.funding,p.net,p.other,p.why,cash,p.best]);
  }
  if(!r.breach){eq(cash,bal(0));eq(l+s,r.net);eq(prior+dec,r.net)}
  if(['one','ethFirst','risk'].includes(mode))assert(!extra);
  summary.push([name,id,mode,F,S,delay,cn(begin0),cn(end),r.n,r.w,r.wr,r.net,bal(0),bal(.6),bal(.65),r.dd,r.low,r.minHead,r.fees,r.slip,r.funding,r.tps,r.minTake,l,s,extra,addon,r.collisions,r.streak,r.firstDenied,r.breach?.at,trades.length?cn(trades.at(-1).out):'',sub5,prior,dec,r.held,r.raw]);
 }
}
assert.equal(tests,54);assert.equal(summary.length,91);
for(const [f,rr] of [['continuous.csv',summary],['continuous-ledger.csv',ledger]]){
 const v='\ufeff'+rr.map(r=>{assert.equal(r.length,rr[0].length);return r.map(fmt).join(',')}).join('\r\n')+'\r\n';
 const fp=path.join(here,f);
 if(process.argv.includes('--save')&&!fs.existsSync(fp))fs.writeFileSync(fp,v,{flag:'wx'});
 assert.equal(digest(fs.readFileSync(fp)),digest(v));
 console.log(f,rr.length-1,digest(v));
}
console.log('PASS continuous',summary.length-1,'controls',tests,'trades',ledger.length-1);
