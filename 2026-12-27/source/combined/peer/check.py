from pathlib import Path
import os,sys,subprocess,hashlib
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError('keep assertions enabled')
sums=['SHA256SUMS']+[k+'/SHA256SUMS' for k in 'followup momentum edgeLong tap waves flow room guard peer'.split()]
def check():
 count=0
 for m in sums:
  for line in Path(m).read_text('utf8').splitlines():
   h,n=line.split('  ',1)
   if '--full' not in sys.argv and not n.startswith(('peer/','guard/compare/','guard/carry/')) and not n.endswith(('.mjs','.py')):continue
   assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
   count+=1
 print('PASS digests',count,flush=True)
def run(*args):
 p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode:print(p.stdout[-1500:]);p.check_returncode()
 for l in p.stdout.splitlines():
  if l.startswith(('PASS audit','PASS delayed ','PASS short ','PASS main','PASS omission','PASS episodes','PASS report','PASS same-time','PASS drawdown')):print(l,flush=True)
if __name__=='__main__':
 check()
 py=[sys.executable,'-B','-X','utf8']
 for name in ['pull','next','build','supp','delay','short']:run(*py,'peer/'+name+'.py','--verify')
 if '--all' in sys.argv:
  for name,labels in [('sim',sorted(p.stem for p in Path('peer/out').glob('*.json'))),('supp',['miss','y23','y24']),('delay',['carry','recent','y23','y24']),('short',['carry','recent','y23','y24','month','next'])]:
   for k in labels:
    run('node','--max-old-space-size=5500','peer/'+name+'.mjs','all','--'+k,{'y23':'--jan','y24':'--janfeb'}.get(k,'--fresh'))
  print('PASS replay 33')
 for name in ['audit','delaycheck','shortcheck','events','same','draw','report']:
  run(*py,'peer/'+name+'.py','--check')
 print('PASS final review')
