from pathlib import Path
from zipfile import ZipFile
import hashlib,sys,os
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def store(p,b):
 p=Path(p)
 assert p.resolve().is_relative_to(Path.cwd())
 if '--save' in sys.argv and not p.exists():
  p.parent.mkdir(exist_ok=True,parents=True)
  p.write_bytes(b)
 assert p.read_bytes()==b,p
if __name__=='__main__':
 src=Path(sys.argv[1])
 assert sha(src.read_bytes())=='1aaa1d1ace32000d73b8e901b87aec8f94ff45b2e258718ce270cf9d9b7fa7bf'
 with ZipFile(src) as z:
  n=0
  for line in z.read('SHA256SUMS').decode().splitlines():
   h,key=line.split('  ',1)
   if not (key.startswith(('archive/','step2/','hold/','may/')) or key in ('engine.mjs','inputs.mjs','source-signals.mjs','reference.mjs','variants.mjs','方案锁定.md','补充检验锁定.md')):continue
   b=z.read(key)
   assert sha(b)==h and '..' not in key and not Path(key).is_absolute()
   store(Path('base')/key,b);n+=1
 print('PASS frozen sources',n)
 for f in ['pull.py','archives.py']:
  t=(Path('base/may')/f).read_text('utf8')
  t=t.replace('2026-05-01T','2025-12-01T').replace('2026-06-01T','2026-01-01T')
  from datetime import datetime as dt
  def ms(s):return str(int(dt.fromisoformat(s+'T00:00:00+00:00').timestamp()*1000))
  t=t.replace(ms('2026-04-01'),ms('2025-11-01')).replace(ms('2026-06-10'),ms('2026-01-10'))
  store(Path('new')/f,t.encode())
