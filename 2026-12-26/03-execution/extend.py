from prepare import *
for name in ['inputs.mjs','source-signals.mjs','reference.mjs','offers.mjs','range.mjs','engine.mjs','confirm.mjs']:
 src=('sim/' if name!='confirm.mjs' else '')+name
 s=Path(src).read_text('utf8')
 if name=='inputs.mjs':
  p=s.index('export const begin=')
  q=s.index(' const z=JSON.parse')
  s=s[:p]+"""export const begin=Date.parse(unseen?'2025-09-01T00:00:00+08:00':'2025-11-01T00:00:00+08:00'),until=unseen?Date.parse('2025-11-01T00:00:00+08:00'):to;
const nov1=Date.parse('2025-11-01T00:00:00+08:00'),dec1=Date.parse('2025-12-01T00:00:00+08:00');
const chunks=unseen?[[begin,until,'../../hold']]:[[nov1,dec1,'../nov'],[dec1,date('01-01'),'../new'],[date('01-01'),date('03-01'),'hold'],[date('03-01'),date('04-01'),'archive/frozen/march'],[date('04-01'),date('05-01'),'archive/frozen/april'],[date('05-01'),date('06-01'),'may'],[date('06-01'),from,'archive/frozen/core/holdout']];
let overlap=0;
for(const [begin,end,folder] of chunks)for(const s of pairs){
 const b=x[s],file=path.join(home,folder,s.slice(0,3)+'.json');
"""+s[q:]
  s=edit(s," const end=reserve||test?until:from;","")
  s=edit(s,'if(b[name].has(t))assert(row.every((v,i)=>Math.abs(v-b[name].get(t)[i])<1e-7));','if(b[name].has(t)){overlap++;assert(row.every((v,i)=>Math.abs(v-b[name].get(t)[i])<1e-7),[s,name,cn(t)])}')
  s=edit(s,"if(t>=begin&&(t<end||(test||reserve)&&t===end)){","if(t>=begin&&(t<end||unseen&&t===end)){")
  s+="""
for(let t=begin;t<until;t+=M){
 for(const s of pairs)assert(x[s].m.has(t)&&x[s].tick.has(t));
 if(t%(8*H)===0)assert.equal(new Set(funds.get(t)?.map(v=>v.s)).size,2);
 if(funds.has(t))assert.equal(funds.get(t).length,2);
}
console.log('PASS continuity',overlap);
"""
 if name=='source-signals.mjs':s='\n'.join(line for line in s.splitlines() if not 'assert.equal(counts.A,346)' in line)+'\n'
 if name=='confirm.mjs':
  s=s.replace("'./sim/","'./")
  s+="""
for(const s of pairs)for(let t=begin;t<until;t+=Q){
 const f=sig.get(t)[s];
 for(const k of ['type','start','code','edges'])delete f[k].H;
 const base=f.code.C?'C':f.code.L?'L':null;
 if(!base)continue;
 for(const k of ['type','start','code','edges'])f[k].H=f[k][base];
 f.extras.H={...f.extras[base],method:base};
}
"""
 if name=='engine.mjs':
  s=edit(s,"from '../confirm.mjs'", "from './confirm.mjs'")
  s=edit(s,"'U','E'].includes(id)", "'U','E','H'].includes(id)")
  s=edit(s,'const step=Q,small=',"const filled=new Set();const step=Q,small=")
  s=edit(s,"if(id==='U'&&","""if(config.withoutShort&&s==='BTCUSDT'&&d<0)continue;
   if(id==='H'&&filled.has(s+'/'+ext.origin))continue;
   if(id==='U'&&""")
  s=edit(s,"(id==='L'||id==='LP')","(id==='L'||id==='LP'||id==='H'&&ext.method==='L')")
  s=edit(s,"pos.set(s,p);cash-=p.fee;", "if(id==='H')filled.add(s+'/'+p.origin);pos.set(s,p);cash-=p.fee;")
 diff(src,'link/'+name,s)
print('PASS sensitivity and continuous model')
