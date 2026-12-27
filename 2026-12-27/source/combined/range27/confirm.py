from pathlib import Path
import sys,difflib
d=Path('range27');(d/'confirm').mkdir(exist_ok=True)
def emit(q,b):
 if '--write'in sys.argv and not q.exists():q.write_bytes(b)
 assert q.read_bytes()==b
for source,target in [('skip.mjs','later.mjs'),('shortBase.mjs','laterBase.mjs'),('shortDouble.mjs','laterDouble.mjs')]:
 p=d/source;q=d/target;a=p.read_text('utf8')
 if source=='skip.mjs':
  b=a.replace("from './short","from './later").replace("['LG','LGB','LGR','LGM','LGD','LGN']","['LG','LGW','LGF']").replace("(d.rangeMode==='D'?2:1)*M","6*M").replace("path='range27/out/'","path='range27/confirm/'")
 else:
  b=a.replace("(d.rangeMode==='D'?2:1)*M","6*M").replace("['M','D','B','R'].includes(d.rangeMode)","['W','F'].includes(d.rangeMode)")
  b=b.replace("    const why=d.positions[s]?'持仓':offers.has(s)||d.queue[s]||d.deferred[s]?'趋势优先':enter(d,s,t,i,rules[s]);","""    const qualify=v=>box.dir*(v-box.close)>0&&box.dir*(box.mid-v)>0;
    const ok5=qualify(d.closedPrice(s,t-M))&&qualify(quotes[s].price);
    const why=d.positions[s]?'持仓':offers.has(s)||d.queue[s]||d.deferred[s]?'趋势优先':d.rangeMode==='F'&&!ok5?'未确认':enter(d,s,t,i,rules[s]);""")
  assert "const ok5="in b
 assert a!=b
 emit(q,b.encode());emit(d/(target+'.patch'),''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),p.as_posix(),q.as_posix())).encode())
print('PASS confirmation copies 3')
