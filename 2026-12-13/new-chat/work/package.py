from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from shutil import copyfile
import hashlib, json, csv
work=Path(__file__).resolve().parent
root=work.parent/'outputs'
src=work/'develop'
dist=work/'build/dist'
exe=dist/'TideFutures.exe'
docs=src/'README.md'
history=dist/'runtime/backtest.csv'
assert (src/'runtime/backtest.csv').read_bytes()==history.read_bytes()
assert len(list(csv.reader(history.open(encoding='utf-8-sig'))))==247
for file,name in ((exe,'TideFutures.exe'),(docs,'使用说明.md'),(history,'90天回测成交明细.csv'),(work/'home.png','交易面板预览.png')):
 copyfile(file,root/name)
path=root/'TideFutures-Windows.zip'
with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=8) as z:
 for p,name in ((exe,exe.name),(docs,'使用说明.md'),(src/'config.json','config.json'),(history,'90天回测成交明细.csv')):
  z.write(p,'TideFutures/'+name)
 for p in sorted(src.rglob('*')):
  x=p.relative_to(src).as_posix()
  if p.is_file() and (x in ['README.md','TideFutures.spec','config.json','app.py','strategy.py','market.py','broker.py'] or x.startswith(('web/','sample/','tests/')) and '__pycache__' not in x):
   z.write(p,'TideFutures/source/'+x)
 z.writestr('TideFutures/SHA256.txt',hashlib.sha256(exe.read_bytes()).hexdigest()+'  TideFutures.exe\n')
with ZipFile(path) as z:
 assert z.testzip() is None
 assert z.read('TideFutures/TideFutures.exe')==exe.read_bytes()
 assert not any('runtime/' in x for x in z.namelist())
 print(*z.namelist(),sep='\n')
print([(p.name,p.stat().st_size) for p in root.iterdir()])

