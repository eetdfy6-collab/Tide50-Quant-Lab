"""Offline bundle verification. No credentials or network required."""
from pathlib import Path
import os,sys,hashlib,subprocess,shutil
root=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('Assertions disabled')
manifest=(root/'SHA256SUMS').read_text(encoding='utf8').splitlines()
for line in manifest:
    h,n=line.split('  ',1)
    f=(root/n).resolve()
    if not f.is_relative_to(root) or hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise ValueError(n)
print('PASS SHA256',len(manifest),flush=True)
env=os.environ.copy()
env.update(TIDE_BARS='inputs/wave100',TIDE_CODE='inputs/code',PYTHONDONTWRITEBYTECODE='1')
def check(*cmd):
    print('RUN',*cmd[1:],flush=True)
    subprocess.run(cmd,env=env,cwd=root,check=True)
py=[sys.executable,'-B','-X','utf8']
check(*py,'verify_ledgers.py','--fixed')
check(*py,'teacher/check.py')
check(*py,'check_launch.py')
if '--basic' in sys.argv:
    print('PASS BASIC');raise SystemExit(0)
check(*py,'pair/pair.py')
node=shutil.which('node')
if not node:raise RuntimeError('Node.js 24 required for full replay')
check(node,'events/events.mjs')
for script in ('run.mjs','wait.mjs','fix.mjs'):
    check(node,script,'--june')
    check(node,script)
check(node,'rolling.mjs')
check(node,'starttest.mjs')
print('PASS FULL OFFLINE')
