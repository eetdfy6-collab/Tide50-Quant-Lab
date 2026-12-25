import {derive,floorRatio,VARIANTS} from './adaptive.mjs';
import path from 'node:path';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(process.argv.slice(2).find(v=>!v.startsWith('--'))||path.join(here,'bundle'));
process.chdir(root);
const url=n=>pathToFileURL(path.resolve(n)).href,read=name=>fs.readFileSync(name,'utf8').replace(/^\uFEFF/,'');
const digest=b=>createHash('sha256').update(b).digest('hex');
for(const r of read('SHA256SUMS').trim().split(/\r?\n/)){
 const [h,n]=r.split('  ');assert(!path.isAbsolute(n)&&!n.split(/[\\/]/).includes('..'));assert.equal(digest(fs.readFileSync(n)),h,n)
}
process.env.TIDE_BARS=path.resolve('inputs/wave100');process.env.TIDE_CODE=path.resolve('inputs/code');
const mod=code=>import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const header=read('starttest.mjs').split('const src=read(')[0].replace("from './data.mjs'","from '"+url('data.mjs')+"'").replace("from './signals.mjs'","from '"+url('signals.mjs')+"'");
const {begin0}=await mod(header+'\nexport {begin0};');
const {x,pairs,H,M,Q,DAY,from,to,end,cn,date,bars,FIVE,derive:original}=await import(url('data.mjs'));
const {sig}=await import(url('signals.mjs'));
assert.deepEqual([1.9,2,2.999,3,4.99,5].map(v=>floorRatio(v,'tiered')),[.0033,.0028,.0028,.0025,.0025,.002]);
const counts=Object.fromEntries(VARIANTS.map(m=>[m,{}]));
const signals=[['time','symbol','direction','close','ATR_pct','volume','setup','fixed','tiered','surge','aligned']],ex=[];
const dec24=date('12-24'),cut=to;
let checks=0,old=0,post=0;
for(let t=begin0;t<end;t+=Q){
 for(const s of pairs){
  const b=x[s],r=bars(b,t,Q,32),h=Array.from({length:100},(_,j)=>b.hour.get(Math.floor(t/H)*H-(100-j)*H)),v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,1,2].reduce((n,k)=>n+b.v.get(u+k*FIVE)[5],0)]});
  const ref=original(r,h,v),f=sig.get(t)[s],on=[];
  assert.equal(ref.side,f.code.A0||0);
  if(ref.side&&t<cut)old++;
  const label=t>=cut?'test':cn(t).slice(5,7);
  for(const mode of VARIANTS){
   const pre=derive(r,h,null,mode),a=derive(r,h,v,mode);
   assert.equal(pre.side,0);
   if(!pre.needsVolume)assert.equal(a.side,0);
   if(mode==='fixed'||ref.side)assert.equal(a.side,ref.side);
   const count=counts[mode][label]??={needs:0,long:0,short:0};
   if(pre.needsVolume){count.needs++;assert.equal(derive(r,h,[],mode).side,0)}
   if(a.side){
    assert(pre.needsVolume&&a.side===a.trend&&a.entryType);
    if(!ref.side)assert.equal(ref.reason,'波幅不足');
    count[a.side>0?'long':'short']++;
    f.code[mode]=a.side;f.start[mode]=t;f.type[mode]=a.entryType;
    if(t>=cut&&mode==='tiered')ex.push([cn(t),s]);
   }
   on.push(a.side);checks++;
  }
  if(on.some(Boolean))signals.push([cn(t),s,on.find(Boolean),ref.close,ref.atr/ref.close*100,ref.volumeRatio,ref.entryType||derive(r,h,v).entryType,...on]);
 }
}
assert.equal(old,274);
console.log('verified',checks,'prior',old,'extra check',ex);
assert.deepEqual(ex,[['2026-12-24 13:45','BTCUSDT'],['2026-12-24 13:45','ETHUSDT'],['2026-12-24 14:00','BTCUSDT'],['2026-12-24 14:15','BTCUSDT']]);
for(const mode of VARIANTS)console.log(mode,Object.entries(counts[mode]).map(([k,v])=>k+':'+(v.long+v.short)).join(' '));
let sim=read('sim.mjs').replaceAll('./data.mjs',url('data.mjs')).replaceAll('./signals.mjs',url('signals.mjs')).replace("base=id==='A0'","base=true").replace("cap=mode==='fixed'?2:1","cap=2");
const {simulate}=await mod(sim);
const csv=rows=>'\ufeff'+rows.map(z=>z.map(v=>typeof v==='number'?Number(v.toFixed(9)):v??'').join(',')).join('\r\n')+'\r\n';
const write=(name,str)=>{const n=path.join(here,name);if(process.argv.includes('--save')&&!fs.existsSync(n))fs.writeFileSync(n,str,{flag:'wx'});assert.equal(digest(fs.readFileSync(n)),digest(str));};
write('signals.csv',csv(signals));write('requests.json',JSON.stringify(counts,null,2)+'\n');
const months=Array.from({length:6},(_,i)=>{let k=String(i+6).padStart(2,'0'),u=String(i+7).padStart(2,'0');return [k,date(k+'-01'),date(u+'-01')]});
const windows=[...months,['12',date('12-01'),cut],['jun-nov',begin0,date('12-01')],['jul-dec',from,cut],['jun-dec',begin0,cut],['known',cut,end]];
const sum=[['period','version','size','cost','delay','start','end','signals','trades','wins','wr','net','net65','dd','low','fees','slippage','funding','longest','firstDenied','riskStop','minTake','tp','blocked','minHead']];
const deals=[['period','version','size','cost','delay','signal','s','dir','type','start','end','notional','entry','exit','net','fee','slip','fund','reason','second','new','gross']];
const controls=['fixhistory','fixjune'].flatMap(tag=>read('results/'+tag+'-stats.csv').trim().split(/\r?\n/).slice(1).map(r=>r.split(',')));
let checked=0;
for(const [name,lo,hi] of windows)for(const size of ['fixed','risk'])for(const [cost,delay] of [[1,1],[2,1],[1,3]]){
 for(const mode of VARIANTS){
  const {stat:a,trades}=simulate(mode,lo,hi,size,cost,delay);
  if(mode==='fixed'&&size==='fixed'){
   const test=controls.find(v=>v[0]===({known:'extra','jul-dec':'all'}[name]||name)+'_A0_fixed_'+cost+'_'+delay);
   if(test){assert(+test[10]===a.n&&+test[11]===a.w&&Math.abs(+test[20]-a.dd)<1e-6);
    if(a.breach)assert(test[8]);else assert(Math.abs(+test[17]-a.net)<1e-6);checked++}
  }
  if(!a.breach)assert(Math.abs(trades.reduce((n,p)=>n+p.gross-p.slip-p.fee+p.funding,0)-a.net)<1e-6);
  if(size==='fixed'&&cost===1&&delay===1)console.log(name,mode,a.n,a.w,a.net?.toFixed(2)??a.breach.at,a.dd.toFixed(2));
  sum.push([name,mode,size,cost,delay,cn(lo),cn(hi),a.due,a.n,a.w,a.wr,a.net,a.reb65,a.dd,a.low,a.fees,a.slip,a.funding,a.streak,a.firstDenied,a.breach?.at,a.minTake,a.tps,a.blocked,a.minHead]);
  for(const p of trades){
   assert(p.in>p.signal&&p.out>=p.in&&p.notional<=500.00001&&p.d===sig.get(p.signal)[p.s].code[mode]);
   const added=+!sig.get(p.signal)[p.s].code.A0;
   deals.push([name,mode,size,cost,delay,cn(p.signal),p.s,p.d,p.kind,cn(p.in),cn(p.out),p.notional,p.entry,p.exit,p.net,p.fee,p.slip,p.funding,p.why,p.other,added,p.gross]);
  }
 }
}
assert.equal(checked,27);write('results.csv',csv(sum));write('orders.csv',csv(deals));
console.log('PASS tests',checks,'paths',sum.length-1,'controls',checked,'trades',deals.length-1);
