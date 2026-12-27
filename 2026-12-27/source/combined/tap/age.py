from pathlib import Path
import sys,difflib
d=Path('tap')
for src,dst in [('study.mjs','age.mjs'),('extraBase.mjs','ageBase.mjs'),('extraDouble.mjs','ageDouble.mjs')]:
 a=b=(d/src).read_text('utf8')
 if src=='study.mjs':
  b=b.replace("'./extraBase.mjs'","'./ageBase.mjs'").replace("'./extraDouble.mjs'","'./ageDouble.mjs'").replace("['H','D','J','R','S','F','P','V','C']","['D','F','A','B','I']")
  b=b.replace('priorTap=t;tap=p;',"""priorTap=t;tap=p;
     const old=Array.from({length:300},(_,j)=>x.BTCUSDT.m.get(t-5*M-(j+1)*M)[2]);
     tap.age=1+old.findIndex(px=>px===p.edge);assert(tap.age>0);""")
  b=b.replace("if(later&&(v==='P'", """if(tap&&t===tap.at+M&&!tap.shallow&&'ABI'.includes(v)&&tap.age>=({A:30,B:60,I:120})[v])d.probe=tap;
   if(later&&(v==='P'""")
  b=b.replace("v==='A')?audit","v==='unused')?audit")
  b=b.replace("if(label!=='holdNew'){","{").replace("['H','H2','D','D2','J','J2']","['D','D2','F','F2']").replace("read('edgeLong/'+(n[0]==='J'?'extra':'out')+'/'+label","read('tap/out/'+label").replace("path='tap/out/'","path='tap/age/'")
 else:b=b.replace("!'DJRSFPVC'.includes(v)","!'DJRSFPVCABI'.includes(v)")
 assert a!=b
 for p,s in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),src,dst)))]:
  f=d/p
  if '--generate' in sys.argv:f.write_bytes(s.encode())
  assert f.read_bytes()==s.encode()
(d/'age').mkdir(exist_ok=True)
