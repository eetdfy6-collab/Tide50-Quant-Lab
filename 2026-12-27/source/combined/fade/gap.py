"""Fill price-eligible gaps only, independent of terminal P&L. Bound connections and bytes by date."""
import stream as s,time,sys,concurrent.futures as ex
from common import load
a=[r for r in load('原单对照') if r['n']=='U' and r['g'] in ('y23','y24','y25','y26','recent') and r['可判']=='1' and min(float(r[k])for k in ('last','now'))>=float(r['c'])]
days=sorted(set(i['signal'][:10]for i in a))
need=[d for d in days if not (s.folder/(d+'.json')).exists() and not (s.root/(d+'.json')).exists()]
if '--check' in sys.argv:
 print('PASS price eligible',len(a),'missing days',len(need));raise SystemExit()
s.deadline=time.monotonic()+int(sys.argv[1])
print('Remaining',need,flush=True)
def read(d):
 if time.monotonic()>=s.deadline:return
 try: print('day',s.stream(d),flush=True)
 except Exception as e:print('incomplete',d,repr(e)[:100],flush=True)
with ex.ThreadPoolExecutor(4)as pool:list(pool.map(read,need))
