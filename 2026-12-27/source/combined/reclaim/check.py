from pathlib import Path
import os,sys,hashlib,subprocess
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise ValueError('need Python assertions')
manifests=['SHA256SUMS']+[s+'/SHA256SUMS' for s in 'followup momentum edgeLong tap waves flow room guard peer reclaim'.split()]
def verify():
 count=0
 for m in manifests:
  for line in Path(m).read_text('utf8').splitlines():
   digest,p=line.split('  ',1)
   if '--full' not in sys.argv and not p.startswith(('peer/','reclaim/')) and not p.endswith(('.py','.mjs')):continue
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
 def py(n):call(sys.executable,'-B','-X','utf8','reclaim/'+n+'.py','--check')
 py('build');py('stress')
 if '--all' in sys.argv:
  for k,groups in [('short',['recent','y23','y24','carry','month','next']),('extra',['recent','y23','y24','carry'])]:
   for label in groups:call('node','--max-old-space-size=5500','reclaim/'+k+'.mjs','all','--'+label,{'y23':'--jan','y24':'--janfeb'}.get(label,'--fresh'))
  print('PASS replays 10')
 py('audit');py('stresscheck');py('report')
 print('PASS final review')
