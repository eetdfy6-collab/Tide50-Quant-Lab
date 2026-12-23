from pathlib import Path
from hashlib import sha256
import json
root=Path(__file__).resolve().parent
s=(root/'src/engine.mjs').read_text(encoding='utf8')
def change(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
change('const stop=step(entry*(1-d*dist)',"const stop=step(entry*(1-d*dist*(a.variant==='wide'?1.25:1))")
change('take=step(entry*(1+d*dist*2)',"take=step(entry*(1+d*dist*(a.variant==='target'?2.5:2))")
change('a.positions[s]={...', 'a.positions[s]={level:i.level,...')
change(" if(t-p.since>=", " if(a.variant==='invalid'&&i&&i.bar>p.since&&d*(i.close-p.level)<=0)return '结构失效';\n if(t-p.since>=")
change("  if(!block){open", "  if(!block&&a.variant==='cap'&&held.filter(v=>Math.sign(v.qty)===i.side).length>=2){a.status[s]='同向已满';continue}\n  if(!block){open")
change('a.ledger.push([t,s,d>0?', "a.ledger.push([t,s,d>0?")
change("i.setup,NOTIONAL,MARGIN,LEVERAGE]);","i.setup,NOTIONAL,MARGIN,LEVERAGE,i.features]);")
for z in [1,2]:
 path=root/'src'/f'research{z}.mjs'
 path.write_text(s.replace('SL=.0006,F=.0005','SL=.0012,F=.0010') if z==2 else s,encoding='utf8')

