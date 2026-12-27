from pathlib import Path
import sys,subprocess as sp,os,hashlib
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise RuntimeError("Assertions required")
manifest=Path('SHA256SUMS')
if manifest.is_file():
 lines=manifest.read_text('utf8').splitlines()
 for line in lines:
  h,f=line.split('  ',1);assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
 print('PASS SHA256',len(lines))
def run(*args):
 p=sp.run(args,stdout=sp.PIPE,stderr=sp.STDOUT,encoding='utf8',errors='replace')
 if p.returncode: print(p.stdout);p.check_returncode()
 print(p.stdout.strip() if 'analysis.py' in args and '--verbose' in sys.argv else next((i for i in p.stdout.splitlines() if i.startswith('PASS')),p.stdout.strip().splitlines()[-1]))
py=[sys.executable,'-B','-X','utf8']
for script in ['make_limit.py','make_delay.py','audit/fixed.py','analysis.py','dashboard.py']:
 run(*py,script,'--check')
for m in ('march','april'):run(*py,m+'24/verify_'+m+'.py','--raw')
if '--all' in sys.argv:
 for item in 'fresh month march24 april24 may24 june24 july august sept outside hold'.split():
  for eng in ['limit','delay']:run('node','--max-old-space-size=5500',eng+'.mjs','all','--'+item)
print('PASS offline checks')
