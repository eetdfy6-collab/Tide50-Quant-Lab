from tickget import *
import sys
lab=Path(sys.argv[1]) if len(sys.argv)>1 else None
need={}
for f in w.glob('events_*.json'):
 for a in json.loads(f.read_bytes()).values():
  k=(a['s'],a['date'][:10]);need[k]=max(need.get(k,0),max(g['buffer']for g in a['hits']))
def fetch(a):
 s,d=a;n=s+'-USDT-SWAP-trades-'+d+'.zip'
 if lab is not None and not (w/(s+'-'+d+'.zip')).exists():
  z=next(lab.rglob(n),None)
  if z:shutil.copyfile(z,w/(s+'-'+d+'.zip'))
 return get(s,d)
with cf.ThreadPoolExecutor(2)as pool:
 for i in pool.map(fetch,sorted(need,key=lambda k:-need[k])):print('ok',i and i.name,flush=True)
