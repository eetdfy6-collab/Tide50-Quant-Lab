from pathlib import Path
import json,difflib,sys,collections
root=Path('regime')
q=json.loads((root/'stress/carry.json').read_bytes())
base=['U','P','L']
def days(n):
 by=collections.defaultdict(float)
 for r in q['trades']:
  if r['n']==n:by[r['signal'][:10]]+=r['net']
 return max(by,key=by.get)
cfg={n:days(n) for n in base}
a=(root/'checksim.mjs').read_text('utf8')
s=a.replace("Array.from('UPALKRSF').flatMap(n=>[n,n+'2'])","Array.from('UPL').flatMap(n=>[n,n+'2',n+'O',n+'O2'])")
s=s.replace(' const yes=({U:true,P:'," const yes=({U:true,P:").replace('d.pass=(...args)=>pass(ctx,id,n,...args);',"""d.pass=(s,bar,...args)=>{
  if(n.includes('O')&&cn(bar).slice(0,10)===readDrop[v])return false;
  return pass(ctx,id,n,s,bar,...args);
 };""")
s=s.replace('const memo=new Map()',"const readDrop=read('regime/remove.json');const memo=new Map()")
s=s.replace("read('regime/out/'+label","read('regime/stress/'+label").replace("['U','U2','P','P2']","['U','U2','P','P2','L','L2']").replace("path='regime/stress/'+label+'.json'","path='regime/drop.json'")
assert "path='regime/drop.json'" in s
for n,v in [('remove.json',json.dumps(cfg)),('drop.mjs',s),('drop.mjs.patch',''.join(difflib.unified_diff(a.splitlines(True),s.splitlines(True),'regime/checksim.mjs','regime/drop.mjs')))]:
 p=root/n
 if '--write' in sys.argv and not p.exists():p.write_bytes(v.encode())
 assert p.read_bytes()==v.encode()
print('PASS excluded days',cfg)
