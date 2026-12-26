from pathlib import Path
from datetime import datetime
import os,sys,difflib,zipfile,hashlib
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def store(f,b):
 p=Path(f)
 assert p.resolve().is_relative_to(Path.cwd())
 if not p.exists() and '--save' in sys.argv:
  p.parent.mkdir(exist_ok=True,parents=True)
  with p.open('xb') as io:io.write(b)
 assert p.read_bytes()==b,f
def edit(t,a,b):
 assert t.count(a)==1,a
 return t.replace(a,b)
def modified(f,t,s):
 u=Path(f).read_text('utf8')
 store(t,s.encode())
 store(t+'.diff',''.join(difflib.unified_diff(u.splitlines(True),s.splitlines(True),f,t)).encode())
if __name__=='__main__':
 if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
  src=Path(sys.argv[1])
  assert sha(src.read_bytes())=='55e545cc8e2f6796977343a4b1c7d1bbbab5a8333e13730ef418a4c9b2d80c39'
  with zipfile.ZipFile(src) as z:
   for row in z.read('SHA256SUMS').decode().splitlines():
    h,n=row.split('  ',1)
    if not (n.startswith(('frozen/base/','frozen/nov/','frozen/new/','hold/')) or n.startswith('link/') and n.endswith('.mjs') or n.startswith(('out/continuous-','out/isolated-')) and n.endswith(('stats.csv','orders.csv'))):continue
    assert not Path(n).is_absolute() and '..' not in n
    b=z.read(n);assert sha(b)==h
    store(Path('prior')/n,b)
 for n in ['pull.py','archives.py']:
  f='prior/hold/'+n
  t=Path(f).read_text('utf8')
  t=t.replace('2025-09-01T','2025-07-01T').replace('2025-11-01T','2025-09-01T').replace('BEGIN+30*DAY','BEGIN+31*DAY')
  def ms(s):return str(int(datetime.fromisoformat(s+'T00:00:00+00:00').timestamp()*1000))
  t=t.replace(ms('2025-08-01'),ms('2025-06-01')).replace(ms('2025-11-10'),ms('2025-09-10'))
  modified(f,'fresh/'+n,t)
 print('PASS prior snapshot',len(list(Path('prior').rglob('*.*'))))
