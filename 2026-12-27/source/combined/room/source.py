from pathlib import Path
import difflib,sys
d=Path('room')
for n in ['jan','out']:(d/n).mkdir(exist_ok=True)
def copy(src,name,b):
 a=Path(src).read_text('utf8')
 for k,c in [(name,b),(name+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),src,'room/'+name)))]:
  p=d/k
  if '--write' in sys.argv:p.write_bytes(c.encode())
  assert p.read_bytes()==c.encode()
for n in ['collect.py','archives.py']:
 src='flow/march/'+n
 a=Path(src).read_text('utf8')
 b=a.replace('2023-03-06T','2023-01-05T').replace('2023-05-05T','2023-03-06T').replace('1676131200000','1670947200000').replace('1684080000000','1678896000000')
 copy(src,'jan/'+n,b)
src='flow/input.mjs'
a=Path(src).read_text('utf8')
b=a.replace('const early=',"const jan=process.argv.includes('--jan'),early=jan||").replace('begin=early?', "begin=jan?Date.parse('2023-01-05T00:00:00+08:00'):early?").replace('until=early?', "until=jan?Date.parse('2023-03-06T00:00:00+08:00'):early?").replace("path.resolve(early?","path.resolve(jan?'room/jan':early?")
copy(src,'input.mjs',b)
print('PASS source')
