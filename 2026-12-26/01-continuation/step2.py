"""Generate the predeclared comparison from the verified first step, without changing it."""
import sys,os,hashlib,difflib
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
out=Path('step2')
out.mkdir(exist_ok=True)
def save(name,s):
 p=out/name;b=s.encode()
 if '--save' in sys.argv and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,name
def edit(s,old,new):
 assert s.count(old)==1,old
 return s.replace(old,new)
for name in ['inputs.mjs','source-signals.mjs','reference.mjs','variants.mjs','engine.mjs','test.mjs']:
 original=Path(name).read_text(encoding='utf8')
 b=original.replace("'./archive/","'../archive/")
 if name=='inputs.mjs':
  b=edit(b,"path.dirname(fileURLToPath(import.meta.url))","path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..')")
  b=edit(b,"export const reserve=process.argv.includes('--reserve');","export const may=process.argv.includes('--may'),reserve=may||process.argv.includes('--reserve');")
  b=edit(b,"begin=reserve?", "begin=may?date('05-01'):reserve?")
  b=edit(b,"until=reserve?", "until=may?date('06-01'):reserve?")
  b=edit(b,"home,reserve?'hold':","home,may?'may':reserve?'hold':")
 if name=='source-signals.mjs':
  b=edit(b,"if(!test&&!process.argv.includes('--reserve'))","if(!test&&!process.argv.includes('--reserve')&&!process.argv.includes('--may'))")
 if name=='variants.mjs':
  b=edit(b,"{A:'B',B:'J',C:'K',D:'L',E:'P',F:'B'}","{A:'B',G:'R'}")
  b+=Path('overlay.txt').read_text(encoding='utf8')
 if name=='engine.mjs':
  b=edit(b,"'BJKLP'.includes","'BJKLPRN'.includes")
  b=edit(b,"'KLP'.includes","'KLPRN'.includes")
 if name=='test.mjs':
  b=edit(b,"march,reserve,lots","march,reserve,may,lots")
  b=edit(b,"const section=reserve?", "const section=may?'may':reserve?")
  b=edit(b,"const cases=reserve?", "const cases=may?[[ 'holdout',begin,until ]]:reserve?")
  b=edit(b,"const k=[section,period,lev,model,fee,slip,delay].join('_');","""const k=[section,period,lev,model,fee,slip,delay].join('_');
 if(model==='A'){
  const copy=simulate('N',lo,hi,lev,fee,slip,delay);
  assert.deepEqual(trades,copy.trades);assert.deepEqual(dayEq,copy.dayEq);
  assert.equal(r.dd,copy.stat.dd);assert.equal(r.n,copy.stat.n);
 }else{
  const seen=new Set();
  for(const z of trades){const key=z.s+z.setup;assert(!seen.has(key));seen.add(key)}
 }""")
  b=edit(b,"const prefix=section+lev;","const prefix='step2/'+section+lev;")
 save(name,b)
 save(name+'.diff',''.join(difflib.unified_diff(original.splitlines(True),b.splitlines(True),name,'step2/'+name)))
 print('PASS',name,hashlib.sha256(b.encode()).hexdigest()[:10])
