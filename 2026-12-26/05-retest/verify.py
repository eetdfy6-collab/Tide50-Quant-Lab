from common import *
import subprocess
def run(*a):
 res=subprocess.run(a,capture_output=True)
 if res.returncode!=0:
  print(res.stdout.decode('utf8','replace')[-240:])
  print(res.stderr.decode('utf8','replace')[-700:]);raise SystemExit(res.returncode)
 print('PASS',*a[1:],flush=True)
def py(*args):run(sys.executable,'-B','-X','utf8',*args)
if Path('SHA256SUMS').exists():
 lines=Path('SHA256SUMS').read_text('utf8').splitlines()
 for r in lines:
  h,f=r.split('  ',1)
  assert Path(f).resolve().is_relative_to(Path.cwd()) and sha(Path(f).read_bytes())==h,f
 print('PASS SHA256',len(lines),flush=True)
for f,h in [('BTC','12c322eb2d30dcaeb78742272d93f1136a281a6c6f722f7d2bff1465083ddf29'),('ETH','6106f8f993b68d18b173bc20ea6f7614b7893a6de92dc62ea9129b2171af4f7b')]:
 assert sha(Path('hold/'+f+'.json').read_bytes())==h
for p in ('common.py','build.py','extras.py','bound.py'):py(p)
py('diagnostic/review.py','base/out')
if '--all' in sys.argv:
 for g in ['hold','fresh','isolated','continuous','joined']:run('node','--max-old-space-size=5000','run.mjs',g)
 run('node','--max-old-space-size=5000','bound.mjs','joined')
 run('node','--max-old-space-size=5000','month.mjs','joined')
py('month.py')
py('audit.py');py('report.py')
print('PASS offline verification')
