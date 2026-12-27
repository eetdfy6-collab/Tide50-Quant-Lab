from pathlib import Path
import os,sys,hashlib,subprocess
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError("Assertions must be active")
def check():
 rows=Path('SHA256SUMS').read_text('utf8').splitlines()
 for line in rows:
  h,name=line.split('  ',1)
  assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h,name
 print('PASS SHA256',len(rows),flush=True)
def py(*args):subprocess.run([sys.executable,'-B','-X','utf8',*args],check=True)
if __name__=='__main__':
 check()
 py('page.py','--check')
 py('report.py','--check')
 if '--all' in sys.argv:
  py('make.py')
  py('may24/verify_may.py','--raw')
  py('exposure/exposure.py')
  for k in ['fresh','month','june24','july','august','sept','outside','hold','may24']:
   subprocess.run(['node','--max-old-space-size=5500','p0.mjs','all','--'+k],check=True)
  print('PASS 9 byte-identical replays')
  check()
 print('PASS offline audit')
