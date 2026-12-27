from pathlib import Path
import hashlib,zipfile,os
os.chdir(Path(__file__).resolve().parent.parent)
p=Path('waves')
m=p/'SHA256SUMS'
files=sorted(f for f in p.rglob('*') if f.is_file() and f!=m and (f.suffix!='.zip' or f.parent!=p) and '__pycache__' not in f.parts)
digest=lambda b:hashlib.sha256(b).hexdigest()
s=''.join(digest(f.read_bytes())+'  '+f.as_posix()+'\n' for f in files).encode()
m.write_bytes(s);assert m.read_bytes()==s
target=p/'前高与多次试探复算.zip'
old=Path('tap/试探压力后的回落.zip')
assert digest(old.read_bytes())=='519353e2a74ee977d3a56722ccbbdf25fa9e479551a577de581070962f76d44c'
import shutil
if target.exists():raise FileExistsError(target)
shutil.copyfile(old,target)
with zipfile.ZipFile(target,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in files+[m]:z.write(f,f.as_posix())
with zipfile.ZipFile(target) as z:
 assert z.testzip()==None
 for sums in ('SHA256SUMS','followup/SHA256SUMS','momentum/SHA256SUMS','edgeLong/SHA256SUMS','tap/SHA256SUMS','waves/SHA256SUMS'):
  for l in z.read(sums).decode('utf8').splitlines():
   h,n=l.split('  ',1);assert digest(z.read(n))==h,n
 assert len(set(z.namelist()))==len(z.namelist())==12708+len(files)+1
 print('PASS archive',len(z.namelist()),target.stat().st_size,digest(target.read_bytes()))
