from pathlib import Path
import sys,os,hashlib,subprocess,shutil
base=Path(__file__).resolve().parent
os.chdir(base)
if not __debug__:raise ValueError('Assertions disabled')
for row in Path('SHA256SUMS').read_text(encoding='utf8').splitlines():
 h,n=row.split('  ',1);f=Path(n).resolve()
 assert f.is_relative_to(base) and hashlib.sha256(f.read_bytes()).hexdigest()==h,n
node=shutil.which('node')
if not node:raise RuntimeError('Install Node 24 for the offline replay')
for name in ('costs.mjs','timing.mjs'):subprocess.run([node,name],check=True)
subprocess.run([sys.executable,'-B','-X','utf8','pair_report.py'],check=True)
print('PASS extended replay')
