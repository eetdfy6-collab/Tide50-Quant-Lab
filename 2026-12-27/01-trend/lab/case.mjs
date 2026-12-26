import {simulate} from './src/engine.mjs';
import {M,DAY,begin,until,cn,to,H} from './src/inputs.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
export {M,DAY,begin,until,cn,to,H};
export const spec={EB:{},W:{wave:true,solo:true},J:{wave:true},X:{wave:true,solo:true,sweep:true},V:{wave:true,solo:true,volume:true},
 D:{block:true},H:{half:true},JD:{wave:true,block:true},T:{wave:true,flat:true,switch:true},F:{wave:true,flat:true},G:{wave:true,solo:true,flat:true},TD:{wave:true,flat:true,switch:true,block:true},
 M:{makerAll:true},P:{wave:true,solo:true,makerW:true},JP:{wave:true,makerW:true}};
export const names=Object.keys(spec),config=['base','double','late','strict'];
export function run(n,m,l,h){
 const k=m==='double'?2:1;
 assert(n in spec&&config.includes(m)&&l>=begin&&h<=until);
 return simulate('L',l,h,100,k*5,k*6,m==='late'?3:1,{model:'C',turn:true,maker:k*2,rule:m==='strict'?'strict':'tick',E:true,B:true,...spec[n]})
}
export function save(n,data){
 const f='out/'+n;
 if(!fs.existsSync(f)&&process.argv.includes('--save')){fs.mkdirSync('out',{recursive:true});fs.writeFileSync(f,data,{flag:'wx'})}
 assert(fs.readFileSync(f).equals(Buffer.from(data)),f)
}
export function table(name,a){
 const keys=Object.keys(a[0]),enc=x=>typeof x==='number'?+x.toFixed(10):x??'';
 save(name+'.csv','\ufeff'+[keys.join(','),...a.map(z=>keys.map(k=>enc(z[k])).join(','))].join('\r\n')+'\r\n')
}
