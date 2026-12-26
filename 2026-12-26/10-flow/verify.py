from common import *
import subprocess
if Path('SHA256SUMS').exists():
 rows=Path('SHA256SUMS').read_text('utf8').splitlines()
 for row in rows:
  h,f=row.split('  ',1)
  assert Path(f).resolve().is_relative_to(Path.cwd()) and sha(Path(f).read_bytes())==h,f
 print('PASS SHA256',len(rows),flush=True)
def run(*args):
 a=subprocess.run(args,capture_output=True)
 if a.returncode:
  print(a.stdout.decode('utf8','replace')[-500:],a.stderr.decode('utf8','replace')[-1100:]);raise SystemExit(a.returncode)
 for ln in a.stdout.decode('utf8').splitlines():
  if ln.startswith(('PASS source','PASS public','PASS books','PASS market','PASS replay','PASS diagnostic','PASS OI-only','PASS accounts','PASS HTML')):print(ln,flush=True)
def py(n):run(sys.executable,'-B','-X','utf8',n)
py('common.py');py('collect.py');py('depth.py')
if '--all' in sys.argv:
 for n,flag in [('replay','--fresh'),('replay','--hold'),('diagnose','--fresh'),('oi_only','--fresh')]:
  run('node','--max-old-space-size=5200',n+'.mjs','all',flag)
py('checkdata.py');py('pages.py')
if '--ui' in sys.argv:py('testpage.py')
print('PASS Flow offline')
