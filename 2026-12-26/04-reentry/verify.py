from prep import *
import subprocess
def run(*args):
 result=subprocess.run(args,capture_output=True)
 if result.returncode:
  print(result.stdout.decode('utf8','replace')[-240:]);print(result.stderr.decode('utf8','replace')[-950:]);raise SystemExit(result.returncode)
 print('PASS',*args[1:],flush=True)
if Path('SHA256SUMS').is_file():
 lines=Path('SHA256SUMS').read_text('utf8').splitlines()
 for row in lines:
  h,n=row.split('  ',1)
  assert Path(n).resolve().is_relative_to(Path.cwd()) and sha(Path(n).read_bytes())==h,n
 print('PASS SHA256',len(lines),flush=True)
for n in ['prep.py','build.py']:run(sys.executable,'-B','-X','utf8',n)
if '--all' in sys.argv:
 for flags in [[],['--unseen'],['--extra']]:
  for script in ['study.mjs','after.mjs']:run('node','--max-old-space-size=5000',script,*flags)
for n in ['audit.py','report.py']:run(sys.executable,'-B','-X','utf8',n)
print('PASS offline review')
