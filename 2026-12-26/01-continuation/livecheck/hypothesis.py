from pathlib import Path
import difflib,sys
r=Path(__file__).resolve().parent
dest=r/'whatif'
dest.mkdir(exist_ok=True)
def save(f,b):
 if not f.exists() and '--save' in sys.argv:f.write_bytes(b)
 assert f.read_bytes()==b
for f in ['adaptive.mjs','candidate.mjs','engine.mjs','market.mjs','fast.mjs']:
 b=(r/f).read_bytes()
 if f=='adaptive.mjs':
  src=b.decode()
  # For neutral hours only, infer direction from hourly EMA. The normal slope and price alignment tests still apply.
  step='const trend=level>.15?1:level<-.15?-1:0;'
  assert src.count(step)==1
  new=src.replace(step,'const trend=level>.15?1:level<-.15?-1:Math.sign(hour.at(-1)[4]-ema(hour).at(-1));')
  b=new.encode()
  save(dest/'adaptive.mjs.diff',''.join(difflib.unified_diff(src.splitlines(True),new.splitlines(True),f,'whatif/'+f)).encode())
 save(dest/f,b)
print('PASS variant')
