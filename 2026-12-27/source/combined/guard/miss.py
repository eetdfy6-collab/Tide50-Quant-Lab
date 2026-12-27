from chain import *
import json
z=json.loads((d/'carry/month.json').read_bytes())
b=sorted([r for r in z['trades'] if r['n']=='A'],key=lambda r:-r['net'])[:2]
assert [i['signal'] for i in b]==['2026-03-01 04:45','2026-01-31 22:45']
for n in ['longabcleanageBase.mjs','longabcleanageDouble.mjs']:
 src='guard/'+n
 a=Path(src).read_text('utf8')
 a=a.replace('  const a=inds[s],v=d.arm;','''  const a=inds[s],v=d.arm;
  if(s==='ETHUSDT' && (d.miss===1||d.miss===3) && a.bar===Date.parse('2026-03-01T04:45:00+08:00')&&a.code.B===1&&a.type.B==='retest')return false;
  if(s==='ETHUSDT' && (d.miss===2||d.miss===3) && a.bar===Date.parse('2026-01-31T22:45:00+08:00')&&a.code.B===-1&&a.type.B==='breakout')return false;''')
 assert 'd.miss' in a
 copy(src,'miss'+n,a)
src='guard/chain.mjs'
a=Path(src).read_text('utf8').replace("from './longabcleanage","from './misslongabcleanage").replace("Array.from('DVAT')","Array.from('AXJO')").replace("method:v.toUpperCase(),","method:'A',miss:'AXJO'.indexOf(v),").replace("path='guard/carry/'","path='guard/missed-'")
a=a.replace("assert(!data.orders.length);const output=","""const old=read('guard/carry/month.json');
for(const k of ['accounts','trades'])assert.deepEqual(data[k].filter(i=>i.n[0]==='A'),old[k].filter(i=>i.n[0]==='A'));
assert.deepEqual(old.trials,data.trials);
assert(!data.orders.length);const output=""")
copy(src,'miss.mjs',a)
print('PASS omission')
