import {simulate} from './sim.mjs';
import {ids,counts,reasons} from './signals.mjs';
import {blind,from,cut,start,to,end,cn,date,base,hashes,verified} from './data.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import path from 'node:path';
const label=blind?'june':'history';
for(const file of ['data.mjs','signals.mjs','sim.mjs','run.mjs'])verified(path.join(base,file),file);
const cfg=blind?[['06',start,end]]:[
 ['train',from,cut],['review',cut,date('12-01')],['12',date('12-01'),to],['extra',to,end],['all',from,to],
 ...[7,8,9,10,11].map(i=>{const m=n=>String(n).padStart(2,'0');return [m(i),date(m(i)+'-01'),date(m(i+1)+'-01')]})];
const stats=[],deals=[],paths=[];
for(const [period,lo,hi] of cfg)for(const id of ids){
 const extra=['A0','A1','B5','B6'].includes(id);
 const choices=[['fixed',1,1],['fixed',2,1],['fixed',1,3],['one',1,1],['risk',1,1],['risk',2,1],['relative',1,1],['relative',2,1]];
 for(const [mode,cost,delay] of choices){
   const {stat,trades,dayEq}=simulate(id,lo,hi,mode,cost,delay);
   const k=[period,id,mode,cost,delay].join('_');
   stats.push({k,period,...stat});
   paths.push({k,dayEq});
   for(const p of trades)deals.push({k,...p,in:cn(p.in),out:cn(p.out),signal:cn(p.signal),setup:cn(p.setup)});
   if((period==='06'||period==='review'||period==='extra')&&mode==='fixed'&&delay===1&&cost===1)
     console.log(period,id,stat.n,stat.w,stat.net?.toFixed(2)??'BREACH',stat.dd.toFixed(1),stat.breach?.at||'-');
 }
}
const target=path.join(base,'results');
assert.equal(new Set(stats.map(a=>a.k)).size,stats.length);
assert(stats.length===cfg.length*ids.length*8);
const csv=rows=>{const keys=Object.keys(rows[0]);return '\ufeff'+[keys.join(','),...rows.map(v=>keys.map(k=>{
 const z=v[k];if(z==null)return '';
 if(typeof z==='object')return [z.at,z.stage,z.eq.toFixed(5),z.req.toFixed(5)].join('|');
 return typeof z==='number'?String(+z.toFixed(9)):z;
}).join(','))].join('\r\n')+'\r\n'};
const files={'stats.csv':csv(stats),'trades.csv':csv(deals),'daily.json':JSON.stringify(paths),'inputs.json':JSON.stringify({hashes,counts,reasons},null,2)};
if(process.argv.includes('--save'))fs.mkdirSync(target,{recursive:true});
for(const [name,content] of Object.entries(files)){
 const f=path.join(target,label+'-'+name);
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,content,{flag:'wx'});
 if(fs.readFileSync(f,'utf8')!==content)throw Error('Reproduction mismatch '+f);
}
console.log('PASS',label,stats.length,deals.length,'breaches',stats.filter(v=>v.breach).length);
