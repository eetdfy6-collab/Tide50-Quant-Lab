from pathlib import Path as P
import sys,hashlib,json,difflib,subprocess,csv,io,collections,tempfile
here=P(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def put(n,b):
 p=here/n
 if not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,n
def table(data):
 s=io.StringIO();w=csv.DictWriter(s,fieldnames=list(data[0]),lineterminator='\n')
 w.writeheader();w.writerows(data)
 return s.getvalue().encode('utf-8-sig')
def run():
 src=P(sys.argv[1]).resolve()
 cloud=P(sys.argv[2]).resolve()
 orig=(cloud/'cloudtest.mjs').read_bytes()
 assert digest(orig)=='08d33e8bd3e69f1d6fc34bf8fd225fe666ff884d3feeb4edfe4cc2a79c66f7c7'
 baseline=json.loads((cloud/'main.json').read_bytes())
 hashes={}
 diff=[]
 def patch(n,b,t):
  hashes[n]=digest(b)
  diff.extend(difflib.unified_diff(b.decode().splitlines(True),t.splitlines(True),fromfile='a/'+n,tofile='b/'+n))
 with tempfile.TemporaryDirectory() as folder:
  base=P(folder)
  for x in ['reference','A','A2']:
   (base/x).mkdir()
   for n in ['engine','candidate','adaptive','market','fast']:
    name=x+'/'+n+'.mjs'
    b=(cloud/name).read_bytes()
    assert b==(src/('reference' if x=='A' else x)/(n+'.mjs')).read_bytes()
    t=b.decode()
    if n=='engine' and x!='reference':
     assert t.count('LIFE=15*DAY')==1
     t=t.replace('LIFE=15*DAY','LIFE=699*DAY')
    patch(name,b,t)
    (base/name).write_bytes(t.encode())
    assert (base/name).read_bytes()==t.encode()
  t=orig.decode()
  t=t.replace("const trend=path.resolve(process.env.TREND_HOME||path.join(base,'../01-trend'));","const trend=path.resolve(process.argv[4]);").replace('lab/src/inputs.mjs','fade/valid.mjs')
  t=t.replace("['A','B','A2','B2']","['A','A2']")
  t=t.replace("probe?'探针结束计价':'15 天到期'","g==='dev'?'15 天到期':'期末结算'")
  t=t.split('const intervals=')[0]+"""assert(begin===dt('2025-01-01')&&until>=dt('2026-12-01')&&(dt('2026-12-01')-begin)/DAY===699);
run('dev',begin,begin+15*DAY);
run('carry',begin,dt('2026-12-01'));
run('y25',begin,dt('2026-01-01'));
run('y26',dt('2026-01-01'),dt('2026-12-01'));
fs.writeFileSync(path.join(base,'answer.json'),JSON.stringify({out,records}),{flag:'wx'});
"""
  patch('cloudtest.mjs',orig,t)
  (base/'cloudtest.mjs').write_bytes(t.encode())
  assert (base/'cloudtest.mjs').read_bytes()==t.encode()
  put('baseline.patch',''.join(diff).encode())
  put('inputs.json',json.dumps(hashes,indent=2).encode())
  subprocess.run(['node','--max-old-space-size=5500',str(base/'cloudtest.mjs'),'all','--fresh',str(src)],check=True,cwd=src)
  a=json.loads((base/'answer.json').read_bytes())
 for v in a['out']:
  i=v['id'];tr=[r for r in a['records'] if r['id']==i]
  assert v['count']==len(tr) and v['w']==sum(z['net']>0 for z in tr)
  assert abs(sum(z['net'] for z in tr)-v['net'])<1e-6
  for z in tr:
   assert abs(z['q']*(z['exitPrice']-z['price'])-z['fee']+z['fund']-z['net'])<1e-6
  if v['g']=='dev':
   assert v==next(j for j in baseline['out'] if j['id']==i)
   assert tr==[r for r in baseline['records'] if r['id']==i]
   print('PASS original 15 days',i,len(tr),'identical trades')
  m=collections.Counter(z['entry'][:7] for z in tr);v.update(end=100+v['net'],pct=100*v['w']/len(tr),months40=sum(k>=40 for k in m.values()))
  print(i,v['count'],round(v['pct'],2),round(v['end'],2),round(v['dd'],2),v['months40'],v['ticks'])
 put('original.csv',table(a['out']))
 put('trades.csv',table(a['records']))
 print('PASS independent balance',len(a['records']))
if __name__=='__main__':run()
