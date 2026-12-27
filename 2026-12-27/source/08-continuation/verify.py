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
def run(*args):
 subprocess.run(args,cwd=root,check=True)
def py(*args):run(sys.executable,'-B','-X','utf8',*args)
def replay():
 py('ordinary.py')
 py('branch.py')
 py('june/verify_june.py','--raw')
 for label in ['fresh','month','june24','july','august','sept','outside','hold']:
  for f in ['replay','reentry','ordinary','branch']:run('node','--max-old-space-size=5500',f+'.mjs','all','--'+label)
 run('node','--max-old-space-size=5500','path.mjs','all','--fresh')
 print('PASS 32 exact JSON replays',flush=True)
if __name__=='__main__':
 check()
 py('overview.py','--check')
 if '--all' in sys.argv:
  replay()
  check()
 print('PASS offline audit')
