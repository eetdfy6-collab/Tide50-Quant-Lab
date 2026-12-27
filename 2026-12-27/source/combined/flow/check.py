from pathlib import Path
import hashlib,sys,os,subprocess
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError('Assertions disabled')
sums=('SHA256SUMS','followup/SHA256SUMS','momentum/SHA256SUMS','edgeLong/SHA256SUMS','tap/SHA256SUMS','waves/SHA256SUMS','flow/SHA256SUMS')
def verify():
 count=0
 for f in sums:
  for line in Path(f).read_text('utf8').splitlines():
   digest,name=line.split('  ',1)
   assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
   count+=1
 print('PASS SHA256',len(sums),count,flush=True)
def run(*args):
 q=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
 if q.returncode:
  print(q.stdout[-1800:]);q.check_returncode()
 for l in q.stdout.splitlines():
  if l.startswith(('PASS','BTC ','ETH ')) and not l.startswith(('PASS continuity','BTC overlap','ETH overlap')):print(l,flush=True)
py=[sys.executable,'-B','-X','utf8']
def engine(k,f,*options):run("node","--max-old-space-size=5600","flow/"+k+".mjs","all","--"+f,*options)
if __name__=='__main__':
 verify()
 run(*py,'flow/exit_build.py')
 run(*py,'flow/reconcile.py')
 run(*py,'flow/march/verified.py','--verify')
 run(*py,'flow/resolve.py','--verify')
 for k in ['sim','exit']:
  for f in sorted((Path('flow')/'out').glob('*.json')):
   if '--all' in sys.argv or f.stem in ('month','early'):engine(k,f.stem)
 engine('sim','month','--micro')
 for k in ('audit','report'):run(*py,'flow/'+k+'.py','--check')
 print('PASS final review')
