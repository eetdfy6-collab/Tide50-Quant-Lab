from pathlib import Path
import difflib,sys
for n in ['collect.py','archives.py']:
 a=Path('tap/holdNew',n).read_text('utf8')
 b=a.replace("2023-07-04T","2023-05-05T").replace("2023-09-02T","2023-07-04T").replace("1686499200000","1681315200000").replace("1694448000000","1689264000000")
 for name,s in [(n,b),(n+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'tap/holdNew/'+n,'waves/holdMay/'+n)))]:
  p=Path('waves/holdMay',name)
  if '--generate' in sys.argv:p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
