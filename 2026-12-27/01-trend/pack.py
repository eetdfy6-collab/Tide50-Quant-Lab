import hashlib,zipfile,subprocess,sys,shutil,tempfile,difflib
from pathlib import Path
root=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def cp(a,b):
    if not b.exists():shutil.copyfile(a,b)
    assert a.read_bytes()==b.read_bytes(),b
for f in ['pull.py','archives.py']:
    a='ref/'+f;b='outside/'+f
    read=lambda path:(root/path).read_text(encoding='utf8').splitlines(True)
    (root/(b+'.patch')).write_bytes(''.join(difflib.unified_diff(read(a),read(b),a,b)).encode())
def allfiles():
    return sorted(f for f in root.rglob('*') if f.is_file() and f.name!='SHA256SUMS' and '__pycache__' not in f.parts)
files=allfiles()
manifest=root/'SHA256SUMS'
manifest.write_bytes(''.join(sha(f)+'  '+f.relative_to(root).as_posix()+'\n' for f in files).encode())
bundle=root.parent/'趋势成交与亏损复算.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for f in files+[manifest]:z.write(f,f.relative_to(root).as_posix())
with tempfile.TemporaryDirectory(dir=root.parent,prefix='readback-') as tmp:
    with zipfile.ZipFile(bundle) as z:
        assert len(z.infolist())==len(files)+1 and z.testzip() is None
        print('PASS ZIP CRC',len(files)+1,flush=True)
        z.extractall(tmp)
    subprocess.run([sys.executable,'-B','-X','utf8','verify.py']+(['--ui'] if '--ui' in sys.argv else []),cwd=tmp,check=True)
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
    for f in [bundle,*sorted((root/'results').glob('*')),*sorted(root.glob('*.md'))]:
        cp(f,dest/f.name)
    print('PASS delivery',len(list(dest.glob('*'))),str(dest))
print('PASS archive',bundle.stat().st_size,sha(bundle),flush=True)
