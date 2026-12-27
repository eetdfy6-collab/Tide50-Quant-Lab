from pathlib import Path
import os,sys,subprocess,hashlib
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError('keep assertions enabled')
sums=['SHA256SUMS']+[k+'/SHA256SUMS' for k in 'followup momentum edgeLong tap waves flow room'.split()]
def check():
 count=0
 for file in sums:
  for line in Path(file).read_text('utf8').splitlines():
   h,n=line.split('  ',1)
   assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
   count+=1
 print('PASS SHA256',len(sums),count,flush=True)
def run(*args):
 p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode:print(p.stdout[-1100:]);p.check_returncode()
 for l in p.stdout.splitlines():
  if l.startswith('PASS ') and 'continuity' not in l:print(l,flush=True)
if __name__=='__main__':
 check()
 py=[sys.executable,'-B','-X','utf8']
 for name in ('build','recent','resolve'):run(*py,'room/'+name+'.py')
 if Path('room/out/jan.json').exists():run(*py,'room/jan/verify.py','--verify')
 if '--all' in sys.argv:
  for f in sorted(Path('room/out').glob('*.json')):
   if f.stem=='recent':run('node','--max-old-space-size=5500','room/recent.mjs','all','--fresh')
   else:run('node','--max-old-space-size=5500','room/sim.mjs','all','--'+f.stem)
 run(*py,'room/audit.py','--check')
 run(*py,'room/report.py','--check')
 print('PASS final review')
