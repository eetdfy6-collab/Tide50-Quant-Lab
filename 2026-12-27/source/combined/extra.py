from pathlib import Path
import difflib
for name in ['strength.mjs','reference/strengthengine.mjs','A2/strengthengine.mjs']:
 a=b=Path(name).read_text('utf8')
 if name=='strength.mjs':
  edits=[('strengthengine.mjs','extraengine.mjs',2),("['A','F','Y','C','X','V','N','G']","['Y','K','O']",1),
  ("  const i=orig[s],d=i.code.B,a=i.atr/i.close,group=band(a);","""  const i=orig[s],d=i.code.B,a=i.atr/i.close,group=band(a);
   if(i.type.B==='retest'&&i.origin==='breakout')i.extreme=plans[s].rows.at(-1)[d>0?2:3];""",1),
  ('function select(v,orig,quotes){',"""function select(v,orig,quotes){
 if(v==='K')return map(s=>{const i=orig[s];return i.type.B==='retest'&&i.origin==='breakout'?{...i,code:{}}:i;});""",1),
  ("if(label!=='janfeb'){","{",1),("const old=read('runs/'+label+'.json');","const old=read('out/'+label+'.json');",1),
  ("['A','F','Y','A2','F2','Y2']","['Y','Y2']",1),
  ("path='out/'+label","path='out/extra_'+label",1),
  ("&&a.origin==='fast'","",0),
  ("&&z.origin==='fast'","&&(n[0]==='O'||z.origin==='fast')",1)]
 else:
  edits=[("'YCVXNG'","'YKO'",2),("&&a.origin==='fast'){","&&(a.origin==='fast'||d.variant==='O')){",1)]
 for k,v,n in edits:
  if n==0:continue
  assert b.count(k)==n,(k,b.count(k))
  b=b.replace(k,v)
 target=name.replace('strength','extra')
 for f,s in [(target,b),(target+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),name,target)))]:
  p=Path(f)
  if not p.exists():p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
print('PASS paired controls')

