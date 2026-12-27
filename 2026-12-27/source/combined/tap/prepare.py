from pathlib import Path
import difflib,sys
for n in ['collect.py','archives.py']:
 a=Path('edgeLong/holdOct',n).read_text('utf8')
 b=a.replace("2023-09-02T","2023-07-04T").replace("2023-11-01T","2023-09-02T").replace("1691769600000","1686499200000").replace("1699718400000","1694448000000").replace("(1000,2000)","(1000,2000,3000)")
 for name,s in [(n,b),(n+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'edgeLong/holdOct/'+n,'tap/holdNew/'+n)))]:
  p=Path('tap/holdNew',name)
  if '--generate' in sys.argv:p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
