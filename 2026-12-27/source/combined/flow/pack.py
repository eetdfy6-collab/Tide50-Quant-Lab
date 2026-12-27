from check import sums,Path,hashlib
import zipfile,shutil
root=Path('flow')
m=root/'SHA256SUMS'
files=sorted(f for f in root.rglob('*') if f.is_file() and f!=m and (f.suffix!='.zip' or f.parent!=root) and '__pycache__' not in f.parts)
assert not any(f.suffix=='.tmp' for f in files)
digest=lambda b:hashlib.sha256(b).hexdigest()
s=''.join(digest(f.read_bytes())+'  '+f.as_posix()+'\n' for f in files).encode()
m.write_bytes(s);assert m.read_bytes()==s
target=root/'量价与逐笔成交复算.zip'
old=Path('waves/前高与多次试探复算.zip')
assert digest(old.read_bytes())=='fee4873af0126da1425fe4a4a8f4140290f550a611b11126a48017a41086e7f0'
if target.exists():raise FileExistsError(target)
shutil.copyfile(old,target)
with zipfile.ZipFile(target,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in files+[m]:z.write(f,f.as_posix())
with zipfile.ZipFile(target) as z:
 assert z.testzip()==None
 for name in sums:
  for l in z.read(name).decode('utf8').splitlines():
   h,n=l.split('  ',1);assert digest(z.read(n))==h,n
 assert len(set(z.namelist()))==len(z.namelist())==15226+len(files)+1
 print('PASS archive',len(z.namelist()),target.stat().st_size,digest(target.read_bytes()))
