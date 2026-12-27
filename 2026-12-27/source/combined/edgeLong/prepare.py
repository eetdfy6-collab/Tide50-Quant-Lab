from pathlib import Path
import difflib
for n in ('collect.py','archives.py'):
 a=Path('momentum/hold23',n).read_text('utf8')
 b=a.replace('2023-11-01T','2023-09-02T').replace('2023-12-31T','2023-11-01T').replace('1696896000000','1691769600000').replace('1704672000000','1699718400000').replace('import pre,itertools','').replace('itertools.chain(archives.rows(),(v for v in pre.rows() if int(v[1][1][-1])<BEGIN))','archives.rows()').replace('<=int(q["fundingTime"])<=END','<=int(q["fundingTime"])<END+M')
 for p,s in [(n,b),(n+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'momentum/hold23/'+n,'edgeLong/holdOct/'+n)))]:
  f=Path('edgeLong/holdOct',p)
  if not f.exists() or '--generate' in __import__('sys').argv:f.write_bytes(s.encode())
  assert f.read_bytes()==s.encode()
