from prepare import *
import subprocess
manifest=Path('SHA256SUMS')
if manifest.is_file():
 lines=manifest.read_text('utf8').splitlines()
 for line in lines:
  h,n=line.split('  ',1);f=Path(n)
  assert f.resolve().is_relative_to(Path.cwd()) and sha(f.read_bytes())==h,n
 print('PASS SHA256',len(lines))
def run(*args):
 r=subprocess.run(args,capture_output=True)
 if r.returncode:
  print(r.stderr.decode('utf8','replace')[-1200:]);raise SystemExit(r.returncode)
 print('PASS',*args[1:],flush=True)
def py(f):run(sys.executable,'-B','-X','utf8',f)
for n in ['prepare.py','build.py','extend.py']:py(n)
if '--all' in sys.argv:
 for arg in [[],['--nov'],['--new'],['--reserve'],['--march'],['--april'],['--may'],['--unseen']]:run('node','run.mjs',*arg)
 for arg in [[],['--unseen']]:
  for file in ['continuous.mjs','extra.mjs']:run('node','--max-old-space-size=5300',file,*arg)
py('audit.py');py('overview.py')
print('PASS offline review')
