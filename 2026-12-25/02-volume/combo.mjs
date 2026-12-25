// Reuse the fixed, verified harness. Substitute Btc-short wait executions for direct entry.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const here=path.dirname(fileURLToPath(import.meta.url));
const asURI=n=>pathToFileURL(path.join(here,n)).href;
function swap(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b)}
let src=fs.readFileSync(path.join(here,'compare.mjs'),'utf8');
src=swap(src,"from './adaptive.mjs'","from '"+asURI('adaptive.mjs')+"'");
src=swap(src,"fileURLToPath(import.meta.url)","fileURLToPath('"+asURI('compare.mjs')+"')");
src=swap(src,"split('const src=read(')","split('const {simulate}=await import(inline(e));')");
src=swap(src,"const {begin0}=await mod(header+'\\nexport {begin0};');","const {e,begin0}=await mod(header+'\\nexport {e,begin0};');");
const old=src.slice(src.indexOf('let sim=read'),src.indexOf('const csv=rows'));
const replacement=[
"let sim=e.replace(\"const variant=id; id='A0'\", \"const variant='C1'\").replace(\"type:{A0:'wait'}\",\"type:{[id]:'wait'}\");",
"assert(sim.includes(\"const variant='C1';const base=true,\")&&sim.includes(\"type:{[id]:'wait'}\"));",
"const {simulate}=await mod(sim);",
].join('\n')+'\n';
src=swap(src,old,replacement);
src=swap(src,"['fixhistory','fixjune']","['waithistory','waitjune']");
src=swap(src,"+'_A0_fixed_'","+'_C1_fixed_'");
src=swap(src,"for(const mode of VARIANTS){\n  const {stat:a,trades}","for(const mode of ['fixed','surge']){\n  const {stat:a,trades}");
src=swap(src,"path.join(here,name);if(process.argv.includes('--save')","path.join(here,'wait-'+name);if(process.argv.includes('--save')");
await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
