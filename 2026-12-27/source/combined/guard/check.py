from pathlib import Path
import sys,hashlib,os,subprocess
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError('keep assertions enabled')
sums=['SHA256SUMS']+[k+'/SHA256SUMS' for k in 'followup momentum edgeLong tap waves flow room guard'.split()]
def check():
 count=0
 for file in sums:
  for line in Path(file).read_text('utf8').splitlines():
   h,n=line.split('  ',1)
   if '--full' not in sys.argv and not n.startswith(('guard/','room/out/')) and not n.endswith(('.mjs','.py')):continue
   assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
   count+=1
 print('PASS digests',count,flush=True)
def run(*args):
 p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode:print(p.stdout[-1500:]);p.check_returncode()
 for l in p.stdout.splitlines():
  if l.startswith(('PASS audit','PASS additional','PASS report','PASS clean ','PASS diagnostic','PASS generated','PASS carry audit','PASS stress audit')):print(l,flush=True)
if __name__=='__main__':
 check()
 py=[sys.executable,'-B','-X','utf8']
 for k in ['build','miss','nov/warm']:run(*py,'guard/'+k+'.py','--verify')
 if '--all' in sys.argv:
  for f in sorted(Path('guard/out').glob('*.json')):
   for k in ['warmSim' if f.stem=='winter' else 'sim','abSim']:
    run('node','--max-old-space-size=5500','guard/'+k+'.mjs','all','--'+f.stem,'--fresh')
  run('node','--max-old-space-size=5500','guard/chain.mjs','all','--month','--fresh')
  run('node','--max-old-space-size=5500','guard/miss.mjs','all','--month','--fresh')
  print('PASS replay 40')
 run(*py,'guard/misscheck.py','--check')
 run(*py,'guard/report.py','--check')
 print('PASS final review')
