from pathlib import Path
import difflib,sys
root=Path('regime')
(root/'counter').mkdir(exist_ok=True)
a=(root/'checksim.mjs').read_text('utf8')
s=a.replace('UPALKRSF','UPLKS').replace("K:normal&&z.d72*dir>=0","K:normal&&z.d96*dir>=0").replace("S:normal&&z.d72*dir>=0","S:normal&&z.d96*dir>=0")
s=s.replace("read('regime/out/'","read('regime/stress/'").replace("['U','U2','P','P2']","['U','U2','P','P2','L','L2']").replace("path='regime/stress/'","path='regime/counter/'")
assert 'K:normal&&z.d96*dir' in s and 'S:normal&&z.d96*dir' in s
for n,b in [('counter.mjs',s),('counter.mjs.patch',''.join(difflib.unified_diff(a.splitlines(True),s.splitlines(True),'regime/checksim.mjs','regime/counter.mjs')))]:
 p=root/n
 if '--write' in sys.argv and not p.exists():p.write_bytes(b.encode())
 assert p.read_bytes()==b.encode()
print('PASS last sensitivity code')
