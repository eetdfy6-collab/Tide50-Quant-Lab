from pathlib import Path
import csv,io,sys,os,json,hashlib,zipfile,difflib,datetime as dt
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(fn,b):
 if isinstance(b,str):b=b.encode()
 f=Path(fn)
 if '--save' in sys.argv and not f.exists():
  f.parent.mkdir(parents=True,exist_ok=True)
  with f.open('xb') as fp:fp.write(b)
 assert f.read_bytes()==b,fn
def read(n):return json.loads(Path(n).read_bytes())
def rd(n):
 with Path(n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(n,head,data):
 s=io.StringIO(newline='');a=csv.writer(s);a.writerow(head.split())
 for r in data:
  assert len(r)==len(head.split()),(n,r)
  a.writerow([round(x,8) if isinstance(x,float) else x for x in r])
 put('results/'+n+'.csv',s.getvalue().encode('utf-8-sig'))
def cn(t):return dt.datetime.fromtimestamp(t/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
if __name__=='__main__':
 assert sha(Path('冻结规则.md').read_bytes())=='ef7273de11f448e8c506002bad611f07b9992637a21bf62abff01511ffb42b48'
 if '--import' in sys.argv:
  src=Path(sys.argv[1]);assert sha(src.read_bytes())=='36a7f9736937615f2cc172624e740ac97775efae54412760183b2a219bed3d6b'
  records=[]
  with zipfile.ZipFile(src) as z:
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,n=line.split('  ',1)
    if n.startswith(('prior/archive/','prior/jan/','lab/')) or n in ['prior/fresh/BTC.json','prior/fresh/ETH.json','prior/audit/verify_pairs.py','out/history-orders.csv','out/history-stats.csv','out/hold-orders.csv','out/hold-stats.csv','reserve/BTC.json','reserve/ETH.json']:
     b=z.read(n);assert sha(b)==h
     dst='baseline/'+n.split('/')[1] if n.startswith('out/') else n
     put(dst,b);records.append(h+'  '+dst)
  put('baseline/SOURCE','\n'.join(records)+'\n')
 lines=Path('baseline/SOURCE').read_text().splitlines()
 for l in lines:
  h,n=l.split('  ',1);assert sha(Path(n).read_bytes())==h,n
 s=Path('lab/src/engine.mjs').read_text()
 ref="const a=ind[s];if(!a.code[id]||a.start[id]<lo)return false;"
 assert s.count(ref)==1
 v=s.replace(ref,ref+"\n    if(config.trendOK&&!config.trendOK(s,t,a.code[id]))return false;")
 put('lab/src/flow-engine.mjs',v)
 put('lab/src/flow-engine.diff',''.join(difflib.unified_diff(s.splitlines(True),v.splitlines(True),'engine.mjs','flow-engine.mjs')))
 print('PASS source',len(lines),sha(s.encode()),sha(v.encode()))
