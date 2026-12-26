from pathlib import Path
import hashlib,sys,os,difflib,zipfile
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(f,b):
 p=Path(f);assert p.resolve().is_relative_to(Path.cwd())
 if isinstance(b,str):b=b.encode()
 if '--save' in sys.argv and not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as file:file.write(b)
 assert p.read_bytes()==b,f
def replace(s,old,new):
 assert s.count(old)==1,old
 return s.replace(old,new)
def change(f,t,s):
 u=Path(f).read_text('utf8')
 put(t,s);put(t+'.diff',''.join(difflib.unified_diff(u.splitlines(True),s.splitlines(True),f,t)))
if __name__=='__main__':
 assert sha(Path('冻结方案.md').read_bytes())=='e1fc25fb255cc4fb99b78865a18abb2b52234d9ac7ad9fd5365f1cab8a007c44'
 if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
  pkg=Path(sys.argv[1])
  assert sha(pkg.read_bytes())=='72542e133ca66982921adb84a8660202b0d2b323bf2cf732ad8eeb12dad0e240'
  manifest=[]
  with zipfile.ZipFile(pkg) as z:
   for r in z.read('SHA256SUMS').decode().splitlines():
    h,n=r.split('  ',1)
    if not(n.startswith(('prior/frozen/','prior/hold/','src/')) and not n.endswith('.diff') or n.startswith('fresh/') and n.endswith('.json') or n.startswith('out/') and n.endswith(('-orders.csv','-stats.csv')) or n in ('events.mjs','冻结方案.md')):continue
    b=z.read(n);assert sha(b)==h
    put('base/'+n,b);manifest.append(r)
  put('base/SOURCE','\n'.join(manifest)+'\n')
 entries=Path('base/SOURCE').read_text('utf8').splitlines()
 for r in entries:
  h,n=r.split('  ',1);assert sha((Path('base')/n).read_bytes())==h
 print('PASS source',len(entries))
