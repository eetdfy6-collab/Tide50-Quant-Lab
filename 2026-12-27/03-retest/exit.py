from pathlib import Path
from hashlib import sha256
import difflib
def patch(p,q,items):
    src=Path(p).read_text('utf8')
    b=src
    for k,v in items:
        assert b.count(k)==1,k
        b=b.replace(k,v)
    Path(q).write_bytes(b.encode())
    Path(q+'.patch').write_bytes(''.join(difflib.unified_diff(src.splitlines(True),b.splitlines(True),p,q)).encode())
    print(p,sha256(Path(p).read_bytes()).hexdigest(),q,sha256(Path(q).read_bytes()).hexdigest())
for name in ['reference','A2']:
    patch(name+'/engine.mjs',name+'/invalid.mjs',[
    ('signal:i.bar,setup:i.start.B};','signal:i.bar,setup:i.start.B,level:edge};'),
    ("else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');","""else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');
  else if(p.kind==='retest'&&t===p.signal+SPAN+M&&i?.bar===p.signal+SPAN&&dir*(i.close-p.level)<=0&&quotes[s].trade&&fillExit(p,quotes[s].trade).net<=0)exit(d,s,t,'首次失守');""")])
patch('measure.mjs','invalid.mjs',[('/engine.mjs','/invalid.mjs') if False else ("'./reference/engine.mjs'","'./reference/invalid.mjs'"),("'./A2/engine.mjs'","'./A2/invalid.mjs'"),
("const names=['A','R','H','V','D','J','C','U','M'];","const names=['Z'];"),
('i.type.B!==\'retest\'||byKey.get(key(s,lastQ)).accept[n[0]]','true'),
('byKey.get(k).accept[n[0]]&&byKey.get(k).originMs===o.setup','byKey.get(k).originMs===o.setup'),
("label+'-orders'","label+'-early-orders'"),("label+'-accounts'","label+'-early-accounts'")])
