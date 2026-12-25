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
BEGIN=int(datetime.fromisoformat("2026-05-01T00:00:00+08:00").timestamp()*1000)
END=int(datetime.fromisoformat("2026-06-01T00:00:00+08:00").timestamp()*1000)
START=BEGIN-8*60*M
S=("BTC","ETH")
paths={"m":"market/history-mark-price-candles","w":"market/history-mark-price-candles","d":"market/history-candles","v":"market/history-candles"}
lock=threading.Lock()
last=0;blocked=0
def throttle():
 global last
 while True:
  with lock:
   t=time.monotonic();wait=max(last+.138,blocked)-t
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
 params["bar"]="15m" if k=="v" else ("1H" if k=="w" else "15m")
 url="https://www.okx.com/api/v5/"+paths[k]+"?"+up.urlencode(params)
 step=60*M if k=="w" else 15*M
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

def jobs():
 for k,n,step,beg in [('m',100,15*M,START),('v',300,15*M,START),('w',100,60*M,BEGIN-100*60*M)]:
  for t in range(END,beg,-n*step):
   for s in S:yield s,k,t,min(n,(t-beg)//step)
allrows={s:{k:[] for k in 'mvw'} for s in S}
with ThreadPoolExecutor(max_workers=10) as pool:
 tasks={pool.submit(job,*arg):arg for arg in jobs()};fails=[]
 for i,f in enumerate(as_completed(tasks),1):
  s,k,t,n=tasks[f]
  try:allrows[s][k].extend(f.result())
  except Exception as err:print('FAIL',err,flush=True);fails.append(tasks[f])
  if i%20==0:print(i,len(tasks),flush=True)
ck(not fails,fails)
for s in S:
 a=allrows[s]
 for k in 'mvw':
  a[k].sort(key=lambda r:int(r[0]))
  beg,step=(BEGIN-100*60*M,60*M) if k=='w' else (START,15*M)
  ck([int(r[0]) for r in a[k]]==list(range(beg,END,step)),k+' timestamp')
 for j,h in enumerate(a['w'][-752:]):
  q=a['m'][4*j:4*j+4]
  ck(q[0][0]==h[0] and [Decimal(q[0][1]),max(Decimal(r[2]) for r in q),min(Decimal(r[3]) for r in q),Decimal(q[3][4])]==list(map(Decimal,h[1:5])),('hour conflict',j))
 out={'q':[[int(r[0]),*map(float,r[1:5])] for r in a['m']],'v':[[int(r[0]),float(r[5])] for r in a['v']],'h':[[int(r[0]),*map(float,r[1:5])] for r in a['w']]}
 b=json.dumps(out,separators=(',',':'),allow_nan=False).encode()
 store(ROOT/(s+'.json'),b)
 print('PASS',s,len(out['q']),len(out['v']),len(out['h']),len(b),hashlib.sha256(b).hexdigest())
