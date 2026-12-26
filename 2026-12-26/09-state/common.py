from pathlib import Path
import sys,os,io,csv,json,hashlib,zipfile,difflib
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(n,b):
 if isinstance(b,str):b=b.encode()
 p=Path(n)
 if not p.exists() and '--save' in sys.argv:
  p.parent.mkdir(exist_ok=True,parents=True)
  with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b,n
def rd(n):
 with open(n,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(n,h,a):
 t=io.StringIO(newline='');w=csv.writer(t);w.writerow(h.split())
 for r in a:
  assert len(r)==len(h.split()),(n,r)
  w.writerow([round(x,7) if isinstance(x,float) else x for x in r])
 put('results/'+n+'.csv',t.getvalue().encode('utf-8-sig'))
if __name__=='__main__':
 if '--import' in sys.argv:
  p=Path(sys.argv[1])
  assert sha(p.read_bytes())=='d134b125cd395fcb90bbcccb32068f6d9b69a25fd95b29271014a14e934b13e7'
  entries=[]
  with zipfile.ZipFile(p) as z:
   for row in z.read('SHA256SUMS').decode().splitlines():
    h,n=row.split('  ',1)
    if n.startswith(('archive/','fresh/','jan/','src/','audit/')) or n in ['wave.mjs','case.mjs','regime.mjs','events.mjs','out/orders.csv','out/stats.csv','out/monthly.csv','研究约定.md']:
     v=z.read(n);assert sha(v)==h;put('prior/'+n,v);entries.append(row)
  put('prior/SOURCE','\n'.join(entries)+'\n')
 entries=Path('prior/SOURCE').read_text().splitlines()
 for row in entries:
  h,n=row.split('  ',1);assert sha(Path('prior',n).read_bytes())==h,n
 print('PASS previous',len(entries),'files')
