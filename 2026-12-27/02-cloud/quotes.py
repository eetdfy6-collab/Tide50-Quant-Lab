"""Public, read-only simultaneous ticker and recent-fill probes. Explicit --fetch for network."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, time, urllib.request as uw, sys
home=Path(__file__).resolve().parent/'public'
home.mkdir(exist_ok=True)
def one(pair):
 s,route=pair
 url='https://www.okx.com/api/v5/market/'+route+'?instId='+s+'-USDT-SWAP'+('&limit=1' if route=='trades' else '')
 start=int(time.time()*1000)
 try:
  with uw.urlopen(uw.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=7) as f:
   data=json.loads(f.read())
  return dict(s=s,kind=route,start=start,end=int(time.time()*1000),data=data)
 except Exception as e:
  return dict(s=s,kind=route,start=start,end=int(time.time()*1000),error=type(e).__name__,code=getattr(e,'code',None))
for i in range(5):
 f=home/f'{i}.json'
 if not f.exists():
  assert '--fetch' in sys.argv
  with ThreadPoolExecutor(max_workers=4) as ex:
   batch=list(ex.map(one,[(s,k) for s in ['BTC','ETH'] for k in ['ticker','trades']]))
  f.write_bytes(json.dumps(batch,separators=(',',':')).encode())
  if i<4:time.sleep(4)
 a=json.loads(f.read_bytes())
 for z in a:
  try:
   assert z['data']['code']=='0'
   p=z['data']['data'][0]
   assert p['instId']==z['s']+'-USDT-SWAP' and float(p['last' if z['kind']=='ticker' else 'px'])>0
   print(i,z['s'],z['kind'],z['end']-int(p['ts']),z['end']-z['start'])
  except (AssertionError,KeyError,IndexError):print(i,z['s'],z['kind'],'unavailable',z.get('code'))
