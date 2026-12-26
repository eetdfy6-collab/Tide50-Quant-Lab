from common import *
import subprocess
if Path('SHA256SUMS').exists():
 rows=Path('SHA256SUMS').read_text('utf8').splitlines()
 for v in rows:
  h,n=v.split('  ',1)
  assert Path(n).resolve().is_relative_to(Path.cwd()) and sha(Path(n).read_bytes())==h,n
 print('PASS SHA256',len(rows),flush=True)
def run(*args):
 r=subprocess.run(args,capture_output=True)
 if r.returncode:
  print(r.stdout.decode('utf8','replace')[-550:]);print(r.stderr.decode('utf8','replace')[-1100:]);raise SystemExit(r.returncode)
 print(r.stdout.decode('utf8').strip().splitlines()[-1],flush=True)
def py(n,*args):run(sys.executable,'-B','-X','utf8',n,*args)
py('common.py');py('build.py')
py('reserve/pull.py','--verify')
py('reserve/verify_dec.py','--jan','prior/jan')
if '--all' in sys.argv:
 for task in ['run','placebo']:
  for mode in ['--fresh','--hold']:
   run('node','--max-old-space-size=5200',task+'.mjs','all',mode)
py('audit/ridge.py')
py('diagnostic.py');py('report.py')
if '--ui' in sys.argv:py('testpage.py')
print('PASS State offline',flush=True)
