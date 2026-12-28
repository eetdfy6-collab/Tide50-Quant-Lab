from pathlib import Path
import sys,os,hashlib,shutil,tempfile,subprocess as sp
p=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Enable assertions')
dig=lambda b:hashlib.sha256(b).hexdigest()
files={}
for s in (p/'SHA256SUMS').read_text(encoding='utf8').splitlines():
 sha,name=s.split('  ',1);f=(p/name).resolve()
 assert f.is_relative_to(p) and f.is_file() and dig(f.read_bytes())==sha,name
 files[name]=sha
with tempfile.TemporaryDirectory()as tmp:
 q=Path(tmp)
 for n in files:
  if n.endswith(('.csv','潮汐核心优化-第二轮.html')):continue
  t=q/n;t.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p/n,t)
 for f in ['audit.py','report.py']:sp.run([sys.executable,'-B','-X','utf8',str(q/f)],cwd=q,check=True)
 for n,sha in files.items():
  if n.endswith(('.html','.csv')):assert dig((q/n).read_bytes())==sha,n
print('Verified',len(files),'files, report and CSV regeneration')

