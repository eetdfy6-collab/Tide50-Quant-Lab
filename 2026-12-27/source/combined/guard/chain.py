from ablate import *
(d/'carry').mkdir(exist_ok=True)
for name in ['abcleanageBase.mjs','abcleanageDouble.mjs']:
 src='guard/'+name
 a=Path(src).read_text('utf8').replace('Array.from({length:31},(_,k)=>k+1)','[699]')
 copy(src,'long'+name,a)
src='guard/abSim.mjs'
a=Path(src).read_text('utf8').replace("from './abcleanage","from './longabcleanage").replace("Array.from('DVFLAT')","Array.from('DVAT')")
beg=a.index('const intervals=[];');end=a.index('const micro=',beg)
a=a[:beg]+"""assert(label==='month'&&begin===dt('2025-01-01')&&until>=dt('2026-12-01'));
const intervals=[['carry',begin,dt('2026-12-01')]];
"""+a[end:]
a=a[:a.index("{\n const old=read('guard/out/'")]+a[a.index("assert(!data.orders.length);const output="):]
a=a.replace("path='guard/compare/'","path='guard/carry/'").replace("'月末结算'","'期末结算'")
copy(src,'chain.mjs',a)
print('PASS chain')
