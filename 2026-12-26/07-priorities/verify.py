from common import *
import subprocess
def run(*args):
 r=subprocess.run(args,capture_output=True)
 if r.returncode:
  print(r.stdout.decode('utf8','replace')[-480:]);print(r.stderr.decode('utf8','replace')[-750:]);raise SystemExit(r.returncode)
 print('PASS',*args[1:],flush=True)
def py(p):run(sys.executable,'-B','-X','utf8',p)
if Path('SHA256SUMS').exists():
 a=Path('SHA256SUMS').read_text('utf8').splitlines()
 for row in a:
  h,f=row.split('  ',1)
  assert Path(f).resolve().is_relative_to(Path.cwd()) and sha(Path(f).read_bytes())==h,f
 print('PASS SHA256',len(a),flush=True)
py('common.py');py('build.py')
for s in ['BTC','ETH']:
 x=json.loads(Path('jan/'+s+'.json').read_bytes());y=json.loads(Path('archive/march/'+s+'.json').read_bytes())
 assert len(x['m'])==len(x['deals'])==85440 and len(x['f'])==179 and len(x['warm'])==100
 assert x['f'][-2:]==y['f'][:2] and x['end']-y['start']==8*3600000
 for k in ('m','deals'):assert x[k][-480:]==y[k][:480]
 for i,v in enumerate(y['warm']):
  a=x['m'][-6000+i*60:][:60]
  assert [a[0][0],max(z[1] for z in a),min(z[2] for z in a),a[-1][3]]==v
 print('PASS continuity',s,flush=True)
if '--all' in sys.argv:
 for g in ['dev','new','all']:run('node','--max-old-space-size=5500','run.mjs',g)
 run('node','--max-old-space-size=5500','extra.mjs','all')
for s in ['checkS/validate.py','check.py','windows.py','report.py']:py(s)
print('PASS offline P0')
