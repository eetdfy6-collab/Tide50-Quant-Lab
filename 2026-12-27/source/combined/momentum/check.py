from pathlib import Path
import os,sys,subprocess,hashlib
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError()
def run(*cmd):
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode: print(p.stdout[-1200:]);p.check_returncode()
 for line in p.stdout.splitlines():
  if line.startswith(('PASS','previous')) and 'continuity' not in line:print(line,flush=True)
py=[sys.executable,'-B','-X','utf8']
for f in ['SHA256SUMS','followup/SHA256SUMS','momentum/SHA256SUMS']:
 lines=Path(f).read_text('utf8').splitlines()
 for l in lines:
  h,n=l.split('  ',1);assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
 print('PASS',f,len(lines),flush=True)
run(*py,'momentum/prepare.py')
run(*py,'momentum/hold23/collect.py','--verify')
run(*py,'momentum/build.py')
if '--all' in sys.argv:
 for item in 'fresh month march24 april24 may24 june24 july august sept outside hold janfeb hold23'.split():
  run('node','--max-old-space-size=5500','momentum/study.mjs','all','--'+item)
run(*py,'momentum/summary.py','--check')
run(*py,'momentum/independent.py','--check')
run(*py,'momentum/verify_totals.py')
print('PASS equity minima and drawdowns')
print('PASS independent review')
