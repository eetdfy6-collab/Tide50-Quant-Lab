from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import os,hashlib
os.chdir(Path(__file__).resolve().parent)
dest=Path('突破强度与确认代价复算.zip')
s=Path('SHA256SUMS')
files=sorted(p for p in Path('.').rglob('*') if p.is_file() and p not in [dest,s] and '__pycache__' not in p.parts)
def h(b):return hashlib.sha256(b).hexdigest()
b=''.join(h(p.read_bytes())+'  '+p.as_posix()+'\n' for p in files).encode()
s.write_bytes(b);assert s.read_bytes()==b
files.append(s)
with ZipFile(dest,'x',compression=ZIP_DEFLATED,compresslevel=3) as z:
 for p in files:z.write(p,p.as_posix())
with ZipFile(dest) as z:
 assert z.namelist()==[p.as_posix() for p in files]
 for p in files:assert z.read(p.as_posix())==p.read_bytes(),p
print('PASS ZIP',len(files),dest.stat().st_size,h(dest.read_bytes()))
