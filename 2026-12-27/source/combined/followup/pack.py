from pathlib import Path
import hashlib,zipfile,os
os.chdir(Path(__file__).resolve().parent.parent)
p=Path('followup')
m=p/'SHA256SUMS'
files=sorted(f for f in p.rglob('*') if f.is_file() and f!=m and f.suffix!='.zip' and '__pycache__' not in f.parts)
digest=lambda b:hashlib.sha256(b).hexdigest()
s=''.join(digest(f.read_bytes())+'  '+f.as_posix()+'\n' for f in files).encode()
m.write_bytes(s);assert m.read_bytes()==s
target=p/'直接突破与独立核验.zip'
old=Path('突破强度与确认代价复算.zip')
assert digest(old.read_bytes())=='99c1561edd0c9d661925082b8a47b82d3f87df1d06f063342406871cf8b33aa4'
import shutil
if target.exists():raise FileExistsError(target)
shutil.copyfile(old,target)
with zipfile.ZipFile(target,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in files+[m]:z.write(f,f.as_posix())
with zipfile.ZipFile(target) as z:
 assert z.testzip()==None
 for sums in ('SHA256SUMS','followup/SHA256SUMS'):
  for l in z.read(sums).decode('utf8').splitlines():
   h,n=l.split('  ',1);assert digest(z.read(n))==h,n
 assert len(set(z.namelist()))==len(z.namelist())==5144+len(files)+1
 print('PASS archive',len(z.namelist()),target.stat().st_size,digest(target.read_bytes()))
