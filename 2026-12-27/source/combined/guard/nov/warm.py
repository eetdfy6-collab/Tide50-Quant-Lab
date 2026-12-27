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
import email.utils as eu, archives
DAY=86400000; M=60000
BEGIN=int(datetime.fromisoformat("2022-10-07T00:00:00+08:00").timestamp()*1000)
END=int(datetime.fromisoformat("2022-12-06T00:00:00+08:00").timestamp()*1000)
START=BEGIN-8*60*M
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
   t=time.monotonic();wait=max(last+.132,blocked)-t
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
def jobs():
 for s in S:
  yield(s,"w",BEGIN,100)
 for low,high in [(START,BEGIN+30*DAY-480*M),(BEGIN+30*DAY-480*M,BEGIN+60*DAY)]:
  ordered=[]
  for k,n in [("v",300),("d",300),("m",100)]:
   step=5*M if k=="v" else M
   for t in range(low,high,step*n):
    for s in S:
     edge=min(t+step*n,high)
     ordered.append((s,k,edge,min(n,(high-t)//step)))
  yield from sorted(ordered,key=lambda x:x[2])
if '--probe' in sys.argv:
 for k,n in [('m',100),('d',300),('w',100)]:
  try: print(k,len(job('BTC',k,BEGIN if k=='w' else START+n*M,n)))
  except Exception as e:print(e);raise
 raise SystemExit()
allrows={s:{k:[] for k in [*paths,"f"]} for s in S}
errors=[]

for sym,rs in archives.rows():
 ck(rs[0]==['instrument_name','funding_rate','funding_time'],"unexpected archive format")
 for token,value,ts in rs[1:]:
  ck(token==sym+'-SWAP' and math.isfinite(float(value)), "funding data")
  allrows[sym[:3]]["f"].append(dict(fundingTime=ts,realizedRate=value))
with ThreadPoolExecutor(max_workers=7) as pool:
 tasks={pool.submit(job,*p):p for p in jobs()}
 for i,f in enumerate(as_completed(tasks),1):
  s,k,t,n=tasks[f]
  try:allrows[s][k].extend(f.result())
  except Exception as e:print("missing",e,flush=True);errors.append(tasks[f])
  if i%100==0:print(i,len(tasks),fmt(time.time()*1000),flush=True)
ck(not errors,errors)
flags=[]
for s in S:
 a=allrows[s]
 for k in ("d","m","v"):
  a[k].sort(key=lambda row:int(row[0]))
  step=5*M if k=="v" else (60*M if k=="w" else M)
  ck([int(row[0]) for row in a[k]]==list(range(START,END,step)),k+" gap")
 for j,q in enumerate(a["v"]):
  d=a["d"][j*5:j*5+5]
  for v in d:
   if Decimal(v[5])==0:flags.append([s,int(v[0]),'zero'])
  if sum(Decimal(v[5]) for v in d)!=Decimal(q[5]):flags.append([s,int(q[0]),'vol'])
  valid=[v for v in d if Decimal(v[5])>0]
  if not valid:
   ck(Decimal(q[5])==0,"zero-volume mismatch")
   print("FLAG empty five minutes",s,fmt(int(q[0])))
   continue
  prices=[Decimal(valid[0][1]),max(Decimal(v[2]) for v in valid),min(Decimal(v[3]) for v in valid),Decimal(valid[-1][4])]
  if prices!=list(map(Decimal,q[1:5])):flags.append([s,int(q[0]),'ohlc'])
  if len(valid)<5:print("PASS checked no-trade minutes",s,q[0],5-len(valid))
 warm=sorted(a["w"],key=lambda r:int(r[0]))
 ck([int(r[0]) for r in warm]==list(range(BEGIN-100*60*M,BEGIN,60*M)),"warm gap")
 rates=sorted([int(q["fundingTime"]),float(q["realizedRate"])] for q in a["f"] if START<=int(q["fundingTime"])<END+M)
 offsets=[t for t,r in rates if t%M]
 ck(all(t%M in (1000,2000,3000) for t in offsets),(s,'non-minute timestamps'))
 print('offset',s,len(offsets))
 rates=[[t-t%M,r] for t,r in rates]
 ck([p[0] for p in rates]==[t for t in range(START,END+M,M) if t%(8*60*M)==0],(s,"funding timestamps require review"))
 for j in range(8):
  h=warm[-8+j]
  batch=a["m"][j*60:j*60+60]
  actual=[Decimal(batch[0][1]),max(Decimal(v[2]) for v in batch),min(Decimal(v[3]) for v in batch),Decimal(batch[-1][4])]
  ck(actual==list(map(Decimal,h[1:5])),(s,"hour warmup mismatch",j))
 z=dict(start=START,end=END,warm=[list(map(float,r[1:5])) for r in warm],m=[list(map(float,r[1:5])) for r in a["m"]],deals=[list(map(float,r[1:6])) for r in a["d"]],f=rates)
 b=json.dumps(z,separators=(",",":"),allow_nan=False).encode()
 store(ROOT/(s+("-early" if PART else "")+".json"),b)
 print(s,fmt(START),fmt(END),len(z["m"]),len(z["deals"]),len(a["v"]),len(rates),len(b),hashlib.sha256(b).hexdigest())

dates=[]
for t in range(BEGIN,END,DAY):
 if t-100*60*M<START:continue
 if any(t-100*60*M<=k<t+DAY for s,k,why in flags):continue
 if dates and dates[-1][-1]==t:dates[-1][-1]=t+DAY
 else:dates.append([t,t+DAY])
store(ROOT/'warm.json',json.dumps(dict(flags=flags,dates=dates)).encode())
print('PASS clean',len(flags),[(fmt(t),int((h-t)/DAY)) for t,h in dates])
