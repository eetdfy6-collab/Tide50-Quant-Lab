from pathlib import Path
import difflib,sys
root=Path('regime')
(root/'stress').mkdir(exist_ok=True)
a=(root/'sim.mjs').read_text('utf8')
b=a.replace('BUVTHLQNPJXZ','UPALKRSF').replace('function environment(s,t){','function environment(s,t,span){').replace('k=key(s,h);','k=key(s,h)+"/"+span;')
b=b.replace('const c=r.slice(1+j*24,25+j*24);','const c=r.slice(97-(4-j)*span,97-(3-j)*span);')
b=b.replace('const z=environment(s,t),v=n[0],normal=',"const v=n[0],z=environment(s,v==='K'?t-H:t,v==='R'?12:v==='S'?18:24),normal=")
b=b[:b.index(' const yes=({')]+""" const yes=({U:true,P:normal&&z.d72*dir>=0,A:normal&&z.d24*dir>=0,L:normal&&z.d96*dir>=0,
   K:normal&&z.d72*dir>=0,R:normal&&z.d72*dir>=0,S:normal&&z.d72*dir>=0,F:normal&&z.d72*dir>0})[v];
"""+b[b.index(" assert(typeof yes==="):]
b=b.replace("if(!['years','winter'].includes(label)){","{").replace("read('reclaim/out/'","read('regime/out/'").replace("['B','B2','U','U2']","['U','U2','P','P2']").replace("i.n===n&&i.g===label","i.n===n").replace("path='regime/out/'","path='regime/stress/'")
assert "v==='K'?t-H" in b and "v==='S'?18" in b
for file,val in [('checksim.mjs',b),('checksim.mjs.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'regime/sim.mjs','regime/checksim.mjs')))]:
 p=root/file
 if '--write' in sys.argv and not p.exists():p.write_bytes(val.encode())
 assert p.read_bytes()==val.encode()
print('PASS sensitivity code')
