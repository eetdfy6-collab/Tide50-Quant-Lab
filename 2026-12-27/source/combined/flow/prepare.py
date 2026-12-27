from pathlib import Path
import sys,difflib
d=Path('flow');(d/'march').mkdir(exist_ok=True);(d/'out').mkdir(exist_ok=True)
def copy(src,dst,a,b):
 for name,s in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),src,'flow/'+dst)))]:
  p=d/name
  if '--write' in sys.argv:p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
for n in ['collect.py','archives.py']:
 src='waves/holdMay/'+n
 a=Path(src).read_text('utf8')
 b=a.replace("2023-05-05T","2023-03-06T").replace("2023-07-04T","2023-05-05T").replace("1681315200000","1676131200000").replace("1689264000000","1684080000000")
 copy(src,'march/'+n,a,b)
src='waves/input.mjs';a=Path(src).read_text('utf8')
b=a.replace('const holdMay=',"const early=process.argv.includes('--early'),holdMay=early||").replace('begin=holdMay?', "begin=early?Date.parse('2023-03-06T00:00:00+08:00'):holdMay?").replace('until=holdMay?', "until=early?Date.parse('2023-05-05T00:00:00+08:00'):holdMay?").replace("path.resolve(holdMay?","path.resolve(early?'flow/march':holdMay?")
copy(src,'input.mjs',a,b)
print('PASS prepare')
