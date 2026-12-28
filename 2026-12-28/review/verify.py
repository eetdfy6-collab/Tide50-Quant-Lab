import tempfile,shutil,sys,subprocess,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
if __name__=='__main__':
 if not __debug__:raise RuntimeError('enable Python assertions')
 entries={}
 for l in (root/'SHA256SUMS').read_text(encoding='utf8').splitlines():
  h,f=l.split('  ',1)
  assert (root/f).resolve().is_relative_to(root) and digest(root/f)==h,f
  entries[f]=h
 print('hash checks',len(entries))
 with tempfile.TemporaryDirectory()as dst:
  z=Path(dst)
  for f in entries:
   if f.startswith('shadow/')or f.endswith(('.csv','.mjs'))or f.startswith('50U')or f.startswith(('novBTC','novETH','BTC','ETH')):continue
   (z/f).parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(root/f,z/f)
  for name in ('audit','compare','verification','report'):
   result=subprocess.run([sys.executable,'-B','-X','utf8',name+'.py'],cwd=z,stdout=subprocess.PIPE,check=True)
   print('OK',name)
  for f,h in entries.items():
   if f.endswith(('.csv','.html'))and f not in ('page.html','before.csv'):assert digest(z/f)==h,f
  print('Recomputed reports match archive')
