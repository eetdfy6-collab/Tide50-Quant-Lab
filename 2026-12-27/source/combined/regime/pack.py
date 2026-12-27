from check import *
import shutil,zipfile
d=Path('regime')
files=sorted(p for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='SHA256SUMS' and (p.parent!=d or p.suffix!='.zip'))
digest=lambda raw:hashlib.sha256(raw).hexdigest()
m=d/'SHA256SUMS'
data=''.join(digest(f.read_bytes())+'  '+f.as_posix()+'\n' for f in files).encode()
if not m.exists():m.write_bytes(data)
assert m.read_bytes()==data
old=Path('reclaim/两轮研究与复算.zip')
assert digest(old.read_bytes())=='9d20d6ea4b116a17f463562fae64cfacc9a1f386072ec9515123054816d86016'
dst=d/'跨年行情研究复算.zip'
if not dst.exists():
 shutil.copyfile(old,dst)
 with zipfile.ZipFile(dst,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for f in files+[m]:z.write(f,f.as_posix())
with zipfile.ZipFile(dst) as z:
 assert len(z.namelist())==len(set(z.namelist()))==24648+len(files)+1
 for manifest in manifests:
  assert z.read(manifest)==Path(manifest).read_bytes()
  for line in z.read(manifest).decode('utf8').splitlines():
   h,n=line.split('  ',1);assert digest(z.read(n))==h,n
 print('PASS archive',len(z.namelist()),dst.stat().st_size,digest(dst.read_bytes()))
