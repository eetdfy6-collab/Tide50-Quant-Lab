"""Reconcile the supplemental paths, statistics and HTML. Run offline with Node 24 and Python 3.11+."""
from pathlib import Path
import hashlib,sys,os,subprocess,shutil
root=Path(__file__).resolve().parent
os.chdir(root)
if not __debug__:raise RuntimeError('Do not disable assertions')
checks=Path('SHA256SUMS').read_text(encoding='utf8').splitlines()
for line in checks:
 digest,f=line.split('  ',1)
 p=(root/f).resolve()
 if not p.is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise RuntimeError('File mismatch '+f)
print('PASS bundle checksums',len(checks),flush=True)
cmd=shutil.which('node')
if not cmd:raise RuntimeError('Node.js 24 is required for price replay')
subprocess.run([cmd,'continuous.mjs'],check=True)
for src in ['check_continuous.py','make_overview.py']:
 subprocess.run([sys.executable,'-B','-X','utf8',src],check=True)
print('PASS continuous offline')
