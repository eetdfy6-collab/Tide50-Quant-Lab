"""Offline verification. Python 3.11, Node.js 24. No account or network access."""
from pathlib import Path
import hashlib,sys,subprocess,os,shutil
root=Path(__file__).resolve().parent
os.chdir(root)
if not __debug__:raise ValueError('Do not use -O')
checks=Path('SHA256SUMS').read_text(encoding='utf8').splitlines()
for line in checks:
 h,k=line.split('  ',1);p=(root/k).resolve()
 if not p.is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(k)
print('PASS checksums',len(checks),flush=True)
py=[sys.executable,'-B','-X','utf8']
def run(*args):
 s=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if s.returncode:print(s.stdout[-850:]);raise SystemExit(s.returncode)
 for line in s.stdout.splitlines():
  if line.startswith('PASS'):print(line,flush=True)
for f in ['prepare.py','audit.py','consistency.py']:run(*py,f)
if '--basic' in sys.argv:print('PASS basic offline');raise SystemExit
node=shutil.which('node')
if not node:raise RuntimeError('Node 24 required')
run(node,'incident.mjs')
for lev in ['30','100']:
 for m in [[],['--april'],['--march']]:
  for arg in [[],['--stage2']]:run(node,'run.mjs',lev,*m,*arg)
run(node,'rolling.mjs')
print('PASS full offline')
