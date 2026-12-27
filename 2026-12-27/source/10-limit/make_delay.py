from pathlib import Path
import difflib,hashlib,sys
for name in ['reference/limitengine.mjs','A2/limitengine.mjs','limit.mjs']:
 a=Path(name).read_text('utf8'); b=a
 if name=='limit.mjs':
  edits=[("data.delayed.filter(test),old.delayed.filter(test)","data.orders.filter(test),old.orders.filter(test)"),('limitengine.mjs','delayengine.mjs'),("['A','F','Y','Z','P','S','B','D','T','W','H']","['B','W']"),("if(!['april24','march24'].includes(label)){", "if(true){"),("read('ref/'+label+'.json')","read('runs/'+label+'.json')"),("['A','F','Y','A2','F2','Y2']","['B','B2']"),("path='runs/'+label","path='runs/delay_'+label")]
 else:edits=[("v==='B'?(market+i.extreme)","(v==='B'||v==='W')?(market+i.extreme)")]
 for k,v in edits:
  assert k in b,k
  b=b.replace(k,v)
 new=name.replace('limit','delay')
 for f,txt in [(new,b),(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),name,new)))]:
  p=Path(f);d=txt.encode()
  if not p.exists() or "--generate" in sys.argv:p.write_bytes(d)
  assert p.read_bytes()==d
  print(f,len(d),hashlib.sha256(d).hexdigest()[:16])
