from pathlib import Path
import difflib,hashlib
d=Path('momentum/hold23');d.mkdir(exist_ok=True)
for f in ['collect.py','archives.py','pre.py']:
 a=Path('janfeb',f).read_text('utf8')
 b=a.replace('2024-01-01T','2023-11-01T').replace('2024-03-01T','2023-12-31T')
 b=b.replace('1702166400000','1696896000000').replace('1709942400000','1704672000000').replace('1701388800000','1696118400000').replace('1706745600000','1701302400000').replace('2023-12.zip','2023-10.zip').replace('2024-01.zip','2023-11.zip')
 b=b.replace("s=='ETH' and t%M==1000","t%M in (1000,2000)")
 for p,x in [(d/f,b),(d/(f+'.patch'),''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'janfeb/'+f,'hold23/'+f)))]:
  if not p.exists() or "--generate" in __import__("sys").argv:p.write_bytes(x.encode())
  assert p.read_bytes()==x.encode()
 print(f,hashlib.sha256(b.encode()).hexdigest()[:16])
