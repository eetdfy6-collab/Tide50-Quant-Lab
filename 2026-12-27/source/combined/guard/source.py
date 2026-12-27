from pathlib import Path
import difflib,sys
d=Path('guard')
for k in ['nov','out']:(d/k).mkdir(exist_ok=True)
def copy(src,name,b):
 a=Path(src).read_text('utf8')
 for k,c in [(name,b),(name+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),src,'guard/'+name)))]:
  p=d/k
  if '--write' in sys.argv:p.write_bytes(c.encode())
  assert p.read_bytes()==c.encode()
for n in ['verify.py','archives.py']:
 src='room/jan/'+n
 a=Path(src).read_text('utf8')
 b=a.replace('2023-01-05T','2022-11-06T').replace('2023-03-06T','2023-01-05T').replace('1670947200000','1665763200000').replace('1678896000000','1673712000000')
 copy(src,'nov/'+n,b)
src='room/input.mjs'
a=Path(src).read_text('utf8')
b=a.replace('const jan=',"const winter=process.argv.includes('--winter'),jan=winter||").replace('begin=jan?', "begin=winter?Date.parse('2022-11-06T00:00:00+08:00'):jan?").replace('until=jan?', "until=winter?Date.parse('2023-01-05T00:00:00+08:00'):jan?").replace("path.resolve(jan?","path.resolve(winter?'guard/nov':jan?")
copy(src,'input.mjs',b)
print('PASS source')
