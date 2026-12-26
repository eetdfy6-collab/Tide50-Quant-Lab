"""Offline verification. With --all it recomputes the ledgers from the included market snapshots."""
from pathlib import Path
import sys,subprocess,hashlib,os
os.chdir(Path(__file__).resolve().parent)
p=Path('SHA256SUMS')
if p.is_file():
 n=0
 for line in p.read_text('utf8').splitlines():
  h,name=line.split('  ',1);f=Path(name)
  assert f.resolve().is_relative_to(Path.cwd()) and hashlib.sha256(f.read_bytes()).hexdigest()==h,name
  n+=1
 print('PASS SHA256',n,flush=True)
def run(*args):
 r=subprocess.run(args,capture_output=True)
 if r.returncode:
  print(r.stdout.decode('utf8','replace')[-1000:],r.stderr.decode('utf8','replace')[-1600:],flush=True)
  raise SystemExit(r.returncode)
 print('PASS',' '.join(args[1:]),flush=True)
def py(f):run(sys.executable,'-B','-X','utf8',f)
py('prepare.py')
py('step2.py')
py('livecheck/hypothesis.py')
run('node','livecheck/replay.mjs')
run('node','livecheck/sensitivity.mjs')
if '--all' in sys.argv:
 for script in ['test.mjs','step2/test.mjs','window.mjs','other.mjs']:
  for lev in ([['30'],['100']] if 'test' in script else [[]]):
   for flags in [[],['--march'],['--april'],['--reserve']]+([['--may']] if script in ['step2/test.mjs','other.mjs'] else []):
    run('node',script,*lev,*flags)
py('audit.py')
py('report.py')
print('PASS full replay' if '--all' in sys.argv else 'PASS ledger and price checks')
