from pathlib import Path
import hashlib,subprocess,sys
root=Path(__file__).resolve().parent
if not __debug__:raise ValueError('assertions required')
def check():
 lines=(root/'SHA256SUMS').read_text('utf8').splitlines()
 for row in lines:
  h,p=row.split('  ',1)
  assert hashlib.sha256((root/p).read_bytes()).hexdigest()==h,p
 print('PASS SHA256',len(lines),flush=True)
def run(*args):subprocess.run(args,cwd=root,check=True)
check()
run(sys.executable,'-B','-X','utf8','page.py')
if '--all' in sys.argv:
 run(sys.executable,'-B','-X','utf8','july/verify_july.py','--raw')
 for f in ['study','loss','early']:
  for flag in (['fresh'] if f=='early' else ['fresh','month','august','july','outside','hold','sept']):
   run('node','--max-old-space-size=5500',f+'.mjs','all','--'+flag)
 check()
print('PASS offline replay audit')
