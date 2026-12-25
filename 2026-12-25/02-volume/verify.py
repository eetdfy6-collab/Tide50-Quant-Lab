from pathlib import Path
import sys,subprocess,os,hashlib,shutil
if not __debug__:raise RuntimeError('Run without -O')
base=Path(__file__).resolve().parent
os.chdir(base)
for row in Path('SHA256SUMS').read_text(encoding='utf8').splitlines():
 h,n=row.split('  ',1);f=Path(n).resolve()
 assert f.is_relative_to(base) and hashlib.sha256(f.read_bytes()).hexdigest()==h,n
print('PASS checksums',flush=True)
subprocess.run([sys.executable,'-B','-X','utf8','check.py'],check=True)
if '--basic' not in sys.argv:
 node=shutil.which('node')
 if not node:raise RuntimeError('Use Node.js 24')
 subprocess.run([sys.executable,'-B','-X','utf8','build.py'],check=True)
 for s in ['may-test.mjs','compare.mjs','combo.mjs','twopos.mjs','launch.mjs']:
  subprocess.run([node,s],check=True)
 print('PASS full offline replay')
else:print('PASS basic offline')
