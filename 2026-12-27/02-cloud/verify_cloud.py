from pathlib import Path
import hashlib,sys,subprocess
root=Path(__file__).resolve().parent
if not __debug__:raise ValueError('Use python without -O')
def verify():
  rows=(root/'SHA256SUMS').read_text('utf8').splitlines()
  for line in rows:
    s,f=line.split('  ',1)
    assert hashlib.sha256((root/f).read_bytes()).hexdigest()==s,f
  print('PASS SHA256',len(rows),flush=True)
def run(*args):
  subprocess.run(args,cwd=root,check=True)
verify()
for f in ['feedcheck.mjs','testbackup.mjs']:run('node',f)
if '--all' in sys.argv:
 for param in ['--fresh','--outside','--hold']:
  for extra in [[],['--retest']]:
   run('node','--max-old-space-size=5300','cloudtest.mjs','all',param,*extra)
for f in ('candles.py','audit_cloud.py'):run(sys.executable,'-B','-X','utf8',f)
verify()
print('PASS cloud reference offline')
