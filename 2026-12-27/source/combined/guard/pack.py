from check import *
import zipfile,shutil
root=Path('guard');m=root/'SHA256SUMS'
files=sorted(f for f in root.rglob('*') if f.is_file() and f!=m and (f.suffix!='.zip' or f.parent!=root) and '__pycache__' not in f.parts)
assert not any(f.suffix=='.tmp' for f in files)
digest=lambda b:hashlib.sha256(b).hexdigest()
b=''.join(digest(f.read_bytes())+'  '+f.as_posix()+'\n' for f in files).encode()
m.write_bytes(b);assert m.read_bytes()==b
old=Path('room/跌回前高与止盈空间复算.zip')
assert digest(old.read_bytes())=='6184861f6d6794fa6c525b9d955b27e7e1ca2c7a0ca30e60bb46bde5d37ca123'
dst=root/'结构止损与利润保护复算.zip'
if dst.exists():raise FileExistsError(dst)
shutil.copyfile(old,dst)
with zipfile.ZipFile(dst,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in files+[m]:z.write(f,f.as_posix())
with zipfile.ZipFile(dst) as z:
 assert len(set(z.namelist()))==len(z.namelist())==20609+len(files)+1
 for manifest in sums:
  for line in z.read(manifest).decode('utf8').splitlines():
   h,n=line.split('  ',1);assert digest(z.read(n))==h,n
 print('PASS archive',len(z.namelist()),dst.stat().st_size,digest(dst.read_bytes()))
