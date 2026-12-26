from pathlib import Path
import sys,os,hashlib,zipfile,difflib
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def store(p,b):
 p=Path(p)
 assert p.resolve().is_relative_to(Path.cwd())
 if '--save' in sys.argv and not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b,p
def edit(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def diff(src,f,s):
 a=Path(src).read_text('utf8');store(f,s.encode());store(f+'.diff',''.join(difflib.unified_diff(a.splitlines(True),s.splitlines(True),src,f)).encode())
if __name__=='__main__':
 if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
  src=Path(sys.argv[1])
  assert sha(src.read_bytes())=='0128949eb546ddd990bf2ee5692a558701732697e24a71d3ec73edce1e50e34a'
  with zipfile.ZipFile(src) as z:
   for line in z.read('SHA256SUMS').decode('utf8').splitlines():
    h,n=line.split('  ',1)
    if not(n.startswith(('base/archive/frozen/core/','base/archive/frozen/march/','base/archive/frozen/april/','base/may/','base/hold/','new/','nov/','out2/')) or (n.startswith('wick/') and n.endswith('.mjs'))):continue
    b=z.read(n)
    assert sha(b)==h and not Path(n).is_absolute() and '..' not in n
    store(Path('frozen',n),b)
 for n in ['archives.py','pull.py']:
  src='frozen/nov/'+n;s=Path(src).read_text('utf8')
  s=s.replace('2025-11-01T','2025-09-01T').replace('2025-12-01T','2025-11-01T')
  from datetime import datetime
  def ms(t):return str(int(datetime.fromisoformat(t+'T00:00:00+00:00').timestamp()*1000))
  s=s.replace(ms('2025-10-01'),ms('2025-08-01')).replace(ms('2025-12-10'),ms('2025-11-10'))
  diff(src,'hold/'+n,s)
 print('PASS snapshot',len(list(Path('frozen').rglob('*.*'))))
