from init import *
import subprocess
def call(*args):
 r=subprocess.run(args,capture_output=True)
 if r.returncode:
  print(r.stderr.decode('utf8','replace')[-1200:]);raise SystemExit(r.returncode)
 print('PASS',*args[1:],flush=True)
if Path('SHA256SUMS').exists():
 lines=Path('SHA256SUMS').read_text('utf8').splitlines()
 for line in lines:
  h,n=line.split('  ',1);p=Path(n)
  assert p.resolve().is_relative_to(Path.cwd()) and sha(p.read_bytes())==h,n
 print('PASS SHA256',len(lines))
for f in ['build.py','wick.py']:call(sys.executable,'-B','-X','utf8',f)
if '--all' in sys.argv:
 for t in ['test100.mjs','wick/test100.mjs']:
  for arg in [[],['--new'],['--reserve'],['--march'],['--april'],['--may']]+([['--nov']] if t.startswith('wick') else []):
   call('node',t,*arg)
for f in ['audit100.py','make100.py']:call(sys.executable,'-B','-X','utf8',f)
print('PASS offline checks')
