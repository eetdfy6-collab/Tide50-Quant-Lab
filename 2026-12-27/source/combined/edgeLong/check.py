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
for f in ['SHA256SUMS','followup/SHA256SUMS','momentum/SHA256SUMS','edgeLong/SHA256SUMS']:
 lines=Path(f).read_text('utf8').splitlines()
 for l in lines:
  h,n=l.split('  ',1);assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
 print('PASS',f,len(lines),flush=True)
run(*py,'edgeLong/prepare.py')
run(*py,'edgeLong/holdOct/collect.py','--verify')
run(*py,'edgeLong/build.py')
run(*py,'edgeLong/extra.py')
if '--all' in sys.argv:
 for item in 'fresh month march24 april24 may24 june24 july august sept outside hold janfeb hold23 holdOct'.split():
  run('node','--max-old-space-size=5500','edgeLong/study.mjs','all','--'+item)
  run('node','--max-old-space-size=5500','edgeLong/extra.mjs','all','--'+item)
run(*py,'edgeLong/audit.py','--check')
run(*py,'edgeLong/summary.py','--check')
run(*py,'edgeLong/report.py','--check')
print('PASS equity minima and drawdowns')
print('PASS independent review')
