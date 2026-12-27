"""Offline local validation. --all also replays each historical period."""
from pathlib import Path
import sys,hashlib,subprocess
root=Path(__file__).resolve().parent
if not __debug__:raise ValueError('requires assertions')
def hashes():
 rows=(root/'SHA256SUMS').read_text('utf8').splitlines()
 for row in rows:
  h,name=row.split('  ',1)
  assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name
 print('PASS SHA256',len(rows),flush=True)
def run(*args):
 r=subprocess.run(args,cwd=root,check=True,stdout=subprocess.PIPE)
 print(r.stdout.decode('utf8').strip(),flush=True)
hashes()
run(sys.executable,'-B','-X','utf8','page.py')
if '--all' in sys.argv:
 run(sys.executable,'-B','-X','utf8','august/verify_august.py','--raw','--fresh','fresh')
 for f in ['replay.mjs','reverse.mjs','events.mjs']:
  for k in (['--fresh'] if f=='events.mjs' else ['--fresh','--month','--august','--sept','--outside','--hold']):
   run('node','--max-old-space-size=5500',f,'all',k)
 hashes()
print('PASS offline verification')
