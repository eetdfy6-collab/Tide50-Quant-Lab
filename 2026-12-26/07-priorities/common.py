from pathlib import Path
import sys,os,io,csv,hashlib,zipfile,json,difflib
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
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
 assert sha(Path('冻结计划.md').read_bytes())=='62281bade717ed344ac56ce94db2e0351af1273b2352080a2c24a5f2c0c72c14'
 if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
  pkg=Path(sys.argv[1]);assert sha(pkg.read_bytes())=='54e9f46bec9a2917ba2a27e07c988effb6996905c7d1e4a8224b9aa093a56bb5'
  entries=[]
  with zipfile.ZipFile(pkg) as z:
   for row in z.read('SHA256SUMS').decode().splitlines():
    h,n=row.split('  ',1)
    if not (n.startswith('prior/prior/base/prior/frozen/') or n.startswith(('prior/base/prior/frozen/','prior/base/prior/hold/','prior/base/fresh/','prior/hold/','march/')) and n.endswith(('.json','.py','.csv','.md','.mjs')) or n.startswith('src/') and n.endswith('.mjs') or n in ('regime.mjs','events.mjs','layout.txt','预先固定的规则.md','out/full-stats.csv','out/full-orders.csv','out/full-windows.csv')):continue
    b=z.read(n);assert sha(b)==h
    put('archive/'+n,b);entries.append(row)
  put('archive/SOURCE','\n'.join(entries)+'\n')
 entries=Path('archive/SOURCE').read_text('utf8').splitlines()
 for row in entries:
  h,n=row.split('  ',1);assert sha(Path('archive',n).read_bytes())==h
 print('PASS source',len(entries))
