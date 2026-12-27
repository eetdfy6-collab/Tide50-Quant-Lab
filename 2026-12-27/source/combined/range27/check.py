from pathlib import Path
import hashlib,subprocess,sys,os
os.chdir(Path(__file__).resolve().parent.parent)
assert __debug__
d=Path('range27')
def run(*args):subprocess.run(args,check=True)
def py(n,*args):run(sys.executable,'-B','-X','utf8','range27/'+n+'.py','--check',*args)
files=sorted(p for p in d.rglob('*')if p.is_file() and p.name!='SHA256SUMS'and '__pycache__'not in p.parts)
b=''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.as_posix()+'\n'for f in files).encode()
p=d/'SHA256SUMS'
if '--seal'in sys.argv and not p.exists():p.write_bytes(b)
assert p.read_bytes()==b
print('PASS files',len(files),flush=True)
for n in ['build','confirm']:py(n)
if '--all'in sys.argv:
 for driver,labels in [('skip',['recent','carry','years','y23','y24','winter']),('later',['carry','years','y23','y24'])]:
  for label in labels:run('node','--max-old-space-size=5500','range27/'+driver+'.mjs','all','--'+label,{'y23':'--jan','y24':'--janfeb'}.get(label,'--fresh'))
if '--all'in sys.argv or '--deep'in sys.argv:
 py('audit');py('audit','--winter');py('lateraudit')
for n in ['stats','laterstats','review']:py(n)
assert p.read_bytes()==b
print('PASS range review')
