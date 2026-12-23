"""Cross-check July history against previously saved August warmup, offline."""
from pathlib import Path
import sys,json
from hashlib import sha256
p=Path(__file__).resolve().parent
s=Path(sys.argv[1])
stats={}
for n in ['BTC','ETH','SOL','XRP','BNB']:
 inp=(p/f'{n}.json').read_bytes()
 x=json.loads(inp)
 b=json.loads((s/(n+'.json')).read_text())
 assert len(x['m'])==45120 and len(x['warm'])==100
 assert x['m'][-480:]==b['m'][:480]
 for i in range(100):
  g=x['m'][-6000+60*i:][:60]
  assert len(g)==60
  assert [g[0][0],max(v[1] for v in g),min(v[2] for v in g),g[-1][3]]==b['warm'][i],(n,i)
 stats[n]={'sha256':sha256(inp).hexdigest(),'matchAug1m':480,'matchAug1h':100}
 print(n,'verified',stats[n])
(p/'checks.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
