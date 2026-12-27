from pathlib import Path
import os,sys,hashlib,subprocess
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise ValueError('need Python assertions')
manifests=['SHA256SUMS']+[s+'/SHA256SUMS' for s in 'followup momentum edgeLong tap waves flow room guard peer reclaim regime fade'.split()]
def verify():
 count=0
 for m in manifests:
  for line in Path(m).read_text('utf8').splitlines():
   digest,p=line.split('  ',1)
   if '--full' not in sys.argv and not p.startswith(('fade/','regime/stress/','regime/逐笔.csv')) and not p.endswith(('.py','.mjs')):continue
   assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest,p
   count+=1
 print('PASS digests',count,flush=True)
def call(*args):
 p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode:print(p.stdout);p.check_returncode()
 for line in p.stdout.splitlines():
  if line.startswith('PASS') and 'covered OHLC' not in line and 'continuity' not in line:print(line,flush=True)


if __name__=='__main__':
 verify()
 def py(n,*flags):call(sys.executable,'-B','-X','utf8','fade/'+n+'.py','--check',*flags)
 for n in ['data','build','timebuild','skipbuild','leave']:py(n)
 py('warm','--verify')
 if '--all' in sys.argv:
  for name in ['sim','time','skip']:
   for label in ['carry','years','y23','y24','recent','winter','month','next']:
    call('node','--max-old-space-size=5500','fade/'+name+'.mjs','all','--'+label,{'y23':'--jan','y24':'--janfeb'}.get(label,'--fresh'))
  call('node','--max-old-space-size=5500','fade/leave.mjs','all','--carry','--fresh')
  print('PASS replays 25')
 if '--deep' in sys.argv or '--all' in sys.argv:
  for n in ['audit','timeaudit','skipaudit']:
   for flags in [[],['--winter']]:py(n,*flags)
  py('path');py('before');py('independent');py('leaveaudit')
 for n in ['stats','gap','book','timesummary','skipsummary','regimes','report']:py(n)
 print('PASS final review')
