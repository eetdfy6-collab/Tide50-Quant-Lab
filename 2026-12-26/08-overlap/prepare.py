from pathlib import Path
import zipfile,hashlib,sys,os,difflib
os.chdir(Path(__file__).parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(n,b):
 p=Path(n)
 if isinstance(b,str):b=b.encode()
 if not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b,n
if __name__=='__main__':
 if len(sys.argv)>1:
  src=Path(sys.argv[1])
  assert sha(src.read_bytes())=='df01caaad844e897745601c42ce3a0b2a95d2ab0190d051aa586751b35785e90'
  with zipfile.ZipFile(src) as z:
   lines=[]
   for r in z.read('SHA256SUMS').decode().splitlines():
    h,n=r.split('  ',1)
    if n.startswith('archive/') or n in ['jan/BTC.json','jan/ETH.json','events.mjs','regime.mjs','out/all-orders.csv','out/all-stats.csv','冻结计划.md'] or n.startswith('src/') and n.endswith('.mjs'):
     b=z.read(n);assert sha(b)==h
     a=n if n.startswith(('archive/','jan/')) else 'base/'+n
     write(a,b);lines.append(h+'  '+a)
   write('base/SOURCE','\n'.join(lines)+'\n')
 for r in Path('base/SOURCE').read_text().splitlines():
  h,a=r.split('  ',1);assert sha(Path(a).read_bytes())==h,a
 print('PASS baseline',sha(Path('base/src/engine.mjs').read_bytes()),'plan',sha(Path('研究约定.md').read_bytes()))
