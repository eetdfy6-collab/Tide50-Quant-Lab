from pathlib import Path
import hashlib,zipfile,tempfile,subprocess,sys,shutil
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def deliver(a,b):
    if not b.exists():shutil.copyfile(a,b)
    assert b.read_bytes()==a.read_bytes(),b
files=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts)
index=root/'SHA256SUMS'
index.write_bytes(''.join(sha(p)+'  '+p.relative_to(root).as_posix()+'\n' for p in files).encode())
archive=root.parent/'真假回踩复算.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p in files+[index]:z.write(p,p.relative_to(root).as_posix())
with tempfile.TemporaryDirectory(dir=root.parent,prefix='rtcheck-') as d:
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  print('PASS ZIP CRC',len(z.infolist()),flush=True)
  z.extractall(d)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py']+(['--ui'] if '--ui' in sys.argv else []),cwd=d,check=True)
print('PASS archive',archive.stat().st_size,sha(archive),flush=True)
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
 dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
 for p in [archive,*root.glob('*.md'),*(root/'results').glob('*')]:
  deliver(p,dest/p.name)
  if p.suffix in ['.zip','.html','.md']:print('PASS delivery',p.name,p.stat().st_size,sha(p))
 print('PASS files',len(list(dest.iterdir())))
