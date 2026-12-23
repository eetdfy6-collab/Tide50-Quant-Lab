import json,datetime as dt,hashlib,zipfile,csv,io,urllib.request as u,time,concurrent.futures,math
from pathlib import Path
folder=Path(__file__).parent/'independent'
base='https://data.binance.vision/data/futures/um/monthly/'
def read(path):
 p=folder/path.split('/')[-1]
 for n in range(3):
  try:
   if not p.exists():p.write_bytes(u.urlopen(base+path,timeout=30).read())
   break
  except Exception:
   if n==2:raise
   time.sleep(2)
 with zipfile.ZipFile(p) as z:
  rows=list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
 if not rows[0][0].isdigit():rows=rows[1:]
 return rows
def get(s):
 bars=[];fund=[]
 for month in ['02','03','04','05']:
  r=read('markPriceKlines/'+s+'/1m/'+s+'-1m-2026-'+month+'.zip')
  bars.extend([int(t),float(o),float(h),float(l),float(c)] for t,o,h,l,c,*other in r)
  rates=read('fundingRate/'+s+'/'+s+'-fundingRate-2026-'+month+'.zip')
  fund.extend([int(t),float(rate)] for t,h,rate in rates)
 assert len(bars)==120*1440 and all(t==start+j*60000 and 0<l<=min(o,c)<=max(o,c)<=h<math.inf for j,(t,o,h,l,c) in enumerate(bars))
 assert all(start<=t<end and abs(rate)<.1 for t,rate in fund) and len(fund)>=120*3-1 and all(a[0]<b[0] for a,b in zip(fund,fund[1:]))
 for r in fund:r.append(bars[(r[0]-start)//60000][1])
 p=folder/(s+'.json');p.write_text(json.dumps(dict(bars=bars,funding=fund),separators=(',',':')))
 print(s,len(bars),len(fund),flush=True)
 return {'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
start=int(dt.datetime(2026,2,1,tzinfo=dt.timezone.utc).timestamp()*1000)
end=start+120*86400000
syms=['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT']
with concurrent.futures.ThreadPoolExecutor(3) as ex:
 stats=dict(zip(syms,ex.map(get,syms)))
(folder/'manifest.json').write_text(json.dumps(dict(start=start,endExclusive=end,source=base,symbols=stats)))
