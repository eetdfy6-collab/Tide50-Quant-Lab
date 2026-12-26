from pathlib import Path
import sys,os,io,csv,hashlib,zipfile,json,difflib
os.chdir(Path(__file__).resolve().parent)
def sha(a):return hashlib.sha256(a).hexdigest()
def put(n,b):
 p=Path(n);assert p.resolve().is_relative_to(Path.cwd())
 if isinstance(b,str):b=b.encode()
 if '--save' in sys.argv and not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b,n
def edit(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def change(n,t,s):
 orig=Path(n).read_text('utf8')
 put(t,s);put(t+'.diff',''.join(difflib.unified_diff(orig.splitlines(True),s.splitlines(True),n,t)))
def rd(n):
 with open(n,encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def table(name,head,data):
 a=io.StringIO(newline='');w=csv.writer(a);w.writerow(head.split())
 for r in data:
  assert len(r)==len(head.split()),(name,r)
  w.writerow([round(v,7) if isinstance(v,float) else v for v in r])
 put('reports/'+name+'.csv',a.getvalue().encode('utf-8-sig'))
if __name__=='__main__':
 assert sha(Path('预先固定的规则.md').read_bytes())=='9ddefd3cfcecf09f766e709bb484c5a311c6bd18c7b56e61b48e93b7f2040889'
 if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
  p=Path(sys.argv[1])
  assert sha(p.read_bytes())=='9c5535c83fe253119d39eb1e733a5c51b30326e8e71c355695c4b7dca2bff696'
  report=[]
  with zipfile.ZipFile(p) as z:
   for row in z.read('SHA256SUMS').decode().splitlines():
    h,n=row.split('  ',1)
    if not (n.startswith('base/prior/frozen/') or n.startswith(('base/prior/hold/','base/fresh/','hold/')) and n.endswith('.json') or n.startswith('src/') and n.endswith('.mjs') and not n.endswith(('thin.mjs','bound.mjs')) or n in ['out/joined-orders.csv','out/joined-stats.csv','out/joined-daily.json','out/30days.csv','events.mjs','冻结方案.md','阅读与复算.md']):continue
    b=z.read(n);assert sha(b)==h;put('prior/'+n,b);report.append(row)
  put('prior/SOURCE','\n'.join(report)+'\n')
 manifest=Path('prior/SOURCE').read_text('utf8').splitlines()
 for row in manifest:
  h,n=row.split('  ',1);assert sha(Path('prior',n).read_bytes())==h
 print('PASS source',len(manifest))
