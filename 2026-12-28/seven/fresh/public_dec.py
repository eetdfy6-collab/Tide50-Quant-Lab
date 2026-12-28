"""Public OKX candle validation, no keys. Python 3.11+. Uses a cache of raw response bodies."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from pathlib import Path
from decimal import Decimal
import urllib.request as uw, urllib.parse as up
import math, time, json, hashlib, threading, sys
ROOT=Path(__file__).absolute().parent
RAW=ROOT/"raw"
RAW.mkdir(exist_ok=True)
import email.utils as eu
DAY=86400000; M=60000
BEGIN=int(datetime.fromisoformat("2022-12-01T00:00:00+08:00").timestamp()*1000)
END=int(datetime.fromisoformat("2023-01-01T00:00:00+08:00").timestamp()*1000)
START=BEGIN
PART=False
if PART:END=BEGIN+30*DAY
S=("BTC","ETH")
paths={"m":"market/history-mark-price-candles","w":"market/history-mark-price-candles","d":"market/history-candles","v":"market/history-candles"}
lock=threading.Lock()
last=0;blocked=0
def throttle():
 global last
 while True:
  with lock:
   t=time.monotonic();wait=max(last+.155,blocked)-t
   if wait<=0:
    last=t
    return
  time.sleep(wait)
def retry(delay):
 global blocked
 with lock:blocked=max(blocked,time.monotonic()+delay)
def fmt(t):return datetime.fromtimestamp(t/1000,timezone(timedelta(hours=8))).isoformat()
def ck(q,why):
 if not q: raise ValueError(why)
def store(p,b):
 if not p.exists():
  tmp=p.with_suffix(".tmp")
  tmp.write_bytes(b);tmp.replace(p)
 ck(p.read_bytes()==b,str(p)+" content mismatch")
def job(s,k,end,n):
 global last
 f=RAW/f"{s}-{k}-{end}-{n}.json"
 sym=s+"-USDT-SWAP"
 params={"instId":sym,"after":str(end),"limit":str(n)}
 params["bar"]="5m" if k=="v" else ("1H" if k=="w" else "1m")
 url="https://www.okx.com/api/v5/"+paths[k]+"?"+up.urlencode(params)
 step=5*M if k=="v" else (60*M if k=="w" else M)
 errors=[]
 for trial in range(3):
  try:
   if f.exists():b=f.read_bytes()
   else:
    ck("--verify" not in sys.argv,'missing cache '+str(f))
    throttle()
    r=uw.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"})
    with uw.urlopen(r,timeout=12) as res:b=res.read()
   data=json.loads(b)
   if data.get("code")=="50011":retry(3*2**trial)
   ck(data["code"]=="0",str(data.get("code")))
   a=data["data"]
   ck(len(a)==n,(len(a),n))
   for j,row in enumerate(a):
    ck(int(row[0])==end-(j+1)*step and row[-1]=="1" and len(row)==(6 if k in ("m","w") else 9),(s,k,j,"bad timestamp"))
    o,h,l,c=map(float,row[1:5])
    ck(all(map(math.isfinite,(o,h,l,c))) and h>=max(o,c)>=min(o,c)>=l>0,(s,k,j,"bad OHLC"))
    if k not in ("m","w"):ck(Decimal(row[5])>=0,(s,k,j,"bad volume"))
   store(f,b)
   return a
  except Exception as e:
   errors.append(str(e)[:130])
   if getattr(e,"code",0) in (429,503):
    val=e.headers.get("Retry-After")
    if not val:delay=3*2**trial
    elif val.isdigit():delay=int(val)
    else:delay=max(1,eu.parsedate_to_datetime(val).timestamp()-time.time())
    retry(delay)
   if "--verify" in sys.argv or f.exists():break
   time.sleep(0.5+trial)
 raise ValueError((s,k,end,n,errors))

import zipfile,io
for coin in S:
 name=coin+'-USDT-SWAP-fundingrates-2023-01.zip'
 url='https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202301/'+name+'?v=1001'
 if not (RAW/name).exists():
  with uw.urlopen(uw.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=15) as h:b=h.read()
  assert zipfile.is_zipfile(io.BytesIO(b))
  store(RAW/name,b)
tasks=sorted([(s,k,min(t+M*n,END),min(n,(END-t)//M)) for s in S for k,n in [('d',300),('m',100)] for t in range(START,END,M*n)],key=lambda a:a[2])
with ThreadPoolExecutor(5) as pool:
 futures=[pool.submit(job,*z)for z in tasks]
 for k,f in enumerate(as_completed(futures)):
  f.result()
  if (k+1)%100==0:print('public',k+1,'/',len(tasks),flush=True)
print('complete',len(tasks))



