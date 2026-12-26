from prepare import *
import subprocess
if Path('SHA256SUMS').exists():
 lines=Path('SHA256SUMS').read_text('utf8').splitlines()
 for line in lines:
  h,n=line.split('  ',1);assert Path(n).is_file() and Path(n).resolve().is_relative_to(Path.cwd()) and sha(Path(n).read_bytes())==h,n
 print('PASS SHA256',len(lines),flush=True)
def run(*cmd):
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if r.returncode:
  print(r.stdout.decode('utf8','replace')[-500:]);print(r.stderr.decode('utf8','replace')[-1400:]);raise SystemExit(r.returncode)
 print(r.stdout.decode('utf8').strip().splitlines()[-1],flush=True)
def py(f,*args):run(sys.executable,'-B','-X','utf8',f,*args)
py('prepare.py');py('build.py');py('fresh/capture.py','--verify')
if '--all' in sys.argv:
 run('node','--max-old-space-size=5500','run.mjs','all','--fresh')
 run('node','--max-old-space-size=5500','rolling.mjs','all')
py('audit/verify_pairs.py');py('audit/check_wave.py')
py('windows.py');py('report.py')
if '--ui' in sys.argv:py('testpage.py')
print('PASS Wave offline')
