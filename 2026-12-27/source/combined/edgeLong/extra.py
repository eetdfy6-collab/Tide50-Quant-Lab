from pathlib import Path
import difflib,sys
d=Path('edgeLong')
for src,dst in [('study.mjs','extra.mjs'),('reference.mjs','extraBase.mjs'),('A2.mjs','extraDouble.mjs')]:
 a=b=(d/src).read_text('utf8')
 if src=='study.mjs':
  b=b.replace("'./reference.mjs'","'./extraBase.mjs'").replace("'./A2.mjs'","'./extraDouble.mjs'").replace("['H','N','D','G','L','E','V','W','B']","['H','B','J','U','X','Y']")
  b=b.replace("probe.pre&&v==='B'","probe.pre&&(v==='B'||('JU'.includes(v)&&v===([1,2,3,4,5,6].some(j=>x.BTCUSDT.m.get(t-j*M)[2]>=probe.edge)?'J':'U')))")
  b=b.replace("if(label!=='holdOct'){","{").replace("read('momentum/out/'","read('edgeLong/out/'").replace("['H','H2']","['H','H2','B','B2']").replace("path='edgeLong/out/'","path='edgeLong/extra/'")
 else:
  b=b.replace("!'DEVBW'.includes(v)","!'DEVBWJU'.includes(v)").replace("  else if(t-p.since>=12*H)", """  else if(s==='BTCUSDT'&&dir>0&&t-p.since>=H&&(d.arm==='X'||d.arm==='Y'&&p.kind==='breakout'))exit(d,s,t,'一小时退出');
  else if(t-p.since>=12*H)""")
 assert a!=b
 for p,s in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),src,dst)))]:
  f=d/p
  if '--generate' in sys.argv:f.write_bytes(s.encode())
  assert f.read_bytes()==s.encode()
(d/'extra').mkdir(exist_ok=True)
