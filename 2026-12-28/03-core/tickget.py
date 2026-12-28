from probe import *
from pathlib import Path
import zipfile,hashlib,shutil,time
w=Path(__file__).resolve().parent
def get(sym,d):
 f=w/(sym+'-'+d+'.zip')
 url='https://static.okx.com/cdn/okex/traderecords/trades/daily/'+d.replace('-','')+'/'+sym+'-USDT-SWAP-trades-'+d+'.zip?v=1001'
 for n in range(3):
  try:
   if not f.exists():
    with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25)as h:
     print('request',sym,d,h.headers.get('Content-Length'),flush=True)
     with f.with_suffix('.tmp').open('wb')as o:shutil.copyfileobj(h,o)
     file=f.with_suffix('.tmp')
     assert zipfile.is_zipfile(file);file.replace(f)
   with zipfile.ZipFile(f)as z:
    with z.open(z.namelist()[0])as a:print(f.name,f.stat().st_size,z.namelist()[:1],a.readline(),a.readline(),flush=True)
   return f
  except Exception as e:print(type(e).__name__,str(e)[:80],flush=True);time.sleep(n+2)
if __name__=='__main__':
 for a in [('ETH','2025-08-29'),('BTC','2025-11-21')]:get(*a)
