from common import *
import subprocess
def run(*a):
 r=subprocess.run(a,capture_output=True)
 if r.returncode:
  print(r.stdout.decode('utf8','replace')[-300:]);print(r.stderr.decode('utf8','replace')[-1040:]);raise SystemExit(r.returncode)
 print('PASS',*a[1:],flush=True)
def py(*a):run(sys.executable,'-B','-X','utf8',*a)
if Path('SHA256SUMS').exists():
 lines=Path('SHA256SUMS').read_text('utf8').splitlines()
 for row in lines:
  h,f=row.split('  ',1)
  assert Path(f).resolve().is_relative_to(Path.cwd()) and sha(Path(f).read_bytes())==h,f
 print('PASS SHA256',len(lines),flush=True)
py('common.py');py('build.py');py('auditold/history.py','prior/out')
for s in ['BTC','ETH']:
 first=json.loads(Path('march/'+s+'.json').read_bytes())
 nextdata=json.loads(Path('prior/hold/'+s+'.json').read_bytes())
 assert len(first['m'])==len(first['deals'])==88320 and len(first['warm'])==100 and len(first['f'])==185
 assert first['f'][-2:]==nextdata['f'][:2]
 for v in ('m','deals'):assert first[v][-480:]==nextdata[v][:480]
 for j,h in enumerate(nextdata['warm']):
  a=first['m'][-6000+j*60:][:60]
  assert [a[0][0],max(x[1] for x in a),min(x[2] for x in a),a[-1][3]]==h
 print('PASS stitch',s,flush=True)
if '--all' in sys.argv:
 for g in ['joined','oos','full']:run('node','--max-old-space-size=5000','run.mjs',g)
 run('node','--max-old-space-size=5000','cut.mjs','full')
for n in ['analyse.py','window.py','report.py']:py(n)
print('PASS offline verification')
