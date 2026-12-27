from pathlib import Path
import os,sys,subprocess,hashlib
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError()
def run(*cmd):
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode: print(p.stdout);p.check_returncode()
 for line in p.stdout.splitlines():
  if line.startswith(('PASS','previous')) and 'continuity' not in line:print(line,flush=True)
py=[sys.executable,'-B','-X','utf8']
m=Path('followup/SHA256SUMS')
if m.is_file():
 lines=m.read_text('utf8').splitlines()
 for l in lines:
  h,f=l.split('  ',1);assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
 print('PASS followup SHA256',len(lines),flush=True)
run(*py,'verify.py')
run(*py,'followup/build.py')
if '--all' in sys.argv:
 for item in 'fresh month march24 april24 may24 june24 july august sept outside hold janfeb'.split():
  run('node','--max-old-space-size=5500','followup/study.mjs','all','--'+item)
run(*py,'followup/summary.py','--check')
run(*py,'followup/independent.py')
print('PASS all previous and new equity minima and drawdowns')
print('PASS independent review')
