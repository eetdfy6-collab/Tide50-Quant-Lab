from prepare import *
for name in ['inputs.mjs','source-signals.mjs','reference.mjs','offers.mjs','range.mjs','engine.mjs']:
 n='frozen/wick/'+name;s=Path(n).read_text('utf8')
 if name=='inputs.mjs':
  s=edit(s,"'..','base'","'..','frozen','base'")
  s=edit(s,"'../base/archive/","'../frozen/base/archive/")
  s=edit(s,"export const nov=", "export const unseen=process.argv.includes('--unseen');\nexport const nov=")
  s=edit(s,'fresh=nov||','fresh=unseen||nov||')
  s=edit(s,'begin=nov?', "begin=unseen?Date.parse('2025-09-01T00:00:00+08:00'):nov?")
  s=edit(s,'until=nov?', "until=unseen?Date.parse('2025-11-01T00:00:00+08:00'):nov?")
  s=edit(s,"home,nov?'../nov'", "home,unseen?'../../hold':nov?'../nov'")
 if name=='source-signals.mjs':
  s=edit(s,'if(!process.argv.includes(', "if(!process.argv.includes('--unseen')&&!process.argv.includes(")
  s=s.replace("'../base/archive/","'../frozen/base/archive/")
 if name=='offers.mjs':s=edit(s,"'../base/archive/","'../frozen/base/archive/")
 if name=='engine.mjs':
  s=edit(s,"import {sig} from './range.mjs';","import {sig} from '../confirm.mjs';")
  s=edit(s,"['B','T','S','AT','AS','X','Y']","['B','S','AS','AP','P','C','CP','L','LP','U','E']")
  s=edit(s,"p.entry*(1+d*.0025)","p.entry*(1+d*(id==='E'?.0047:.0025))")
  s=edit(s,"const i=offers.get(s),d=i.code[id],r=lots[s],px=x[s].m.get(t)[1],raw=x[s].tick.get(t)[1];","""const source=offers.get(s),ext=source.extras?.[id],i=ext?{...source,atr:ext.atr,box:ext.box}:source;
   const d=i.code[id],r=lots[s],px=x[s].m.get(t)[1],raw=x[s].tick.get(t)[1];
   if(id==='U'&&[...pos.values()].some(v=>v.d===d)){blocked.add(s+bar);continue}
   if((id==='L'||id==='LP')&&!['wait','range'].includes(i.type[id])&&d*(px/i.close-1)>-.0022)continue;""")
  s=edit(s,'target:p.lock||0,entry:p.entry','origin:p.origin,ref:p.ref,m0:p.m0,target:p.lock||0,entry:p.entry')
  s=edit(s,'initial:stop,take,dist,fee:N*fee','initial:stop,take,dist,origin:ext?.origin??i.bar,ref:ext?.reference??i.close,m0:px,fee:N*fee')
  s=edit(s,'(config.wick?i.box.extreme:edge)','edge')
 diff(n,'sim/'+name,s)
print('PASS source',sha(Path('frozen/wick/engine.mjs').read_bytes()),sha(Path('sim/engine.mjs').read_bytes()))
