"""Frozen public BTC/ETH USDT swaps, 1m mark, 1m tape, 5m controls, funding.
Run capture.py --verify for cached inputs. --fetch fills missing raw public data.
The cache and compact datasets are append-only. No account access required.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib, json, math, os, sys, time, threading
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parent
RAW=ROOT/'raw'
FETCH='--fetch' in sys.argv
M=60000
H=60*M
TZ=timezone(timedelta(hours=8))
def timestamp(t):return int(datetime.fromisoformat(t+'+08:00').timestamp()*1000)
def fmt(t):return datetime.fromtimestamp(t/1000,TZ).isoformat()
BEGIN=timestamp('2026-12-23T10:00')
START=BEGIN-8*H
END=timestamp('2026-12-26T19:45')
OLD_END=timestamp('2026-12-24T21:00')
COINS=('BTC','ETH')
assert END%(15*M)==0
PATHS={'m':'market/history-mark-price-candles','d':'market/history-candles','v':'market/history-candles','f':'public/funding-rate-history'}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def emit(path,b):
 if FETCH and not path.exists():
  with path.open('xb') as fp:fp.write(b)
 if path.read_bytes()!=b:raise ValueError('mismatch '+str(path))
def packed(obj):return json.dumps(obj,separators=(',',':'),allow_nan=False).encode()
delay=0
lock=threading.Lock()
def throttle(extra=0):
 global delay
 with lock:
  now=time.monotonic()
  if extra:delay=max(delay,now+extra)
  if delay>now:time.sleep(delay-now)
  delay=time.monotonic()+.16
def jobs():
 for s in COINS:
  yield s,'f',END+1,40
  for k,n in [('d',300),('m',100),('v',300)]:
   step=5*M if k=='v' else M
   for t in range(START,END,n*step):
    yield s,k,min(t+n*step,END),min(n,(END-t)//step)
def get(s,k,end,n):
 name=f'{s}-{k}-{end}-{n}.json'
 p=RAW/name
 coin=s+'-USDT-SWAP'
 opts={'instId':coin,'after':str(end),'limit':str(n)}
 if k!='f':opts['bar']='5m' if k=='v' else '1m'
 url='https://www.okx.com/api/v5/'+PATHS[k]+'?'+urlencode(opts)
 for trial in range(3):
  try:
   if p.exists():b=p.read_bytes()
   elif FETCH:
    throttle()
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'}),timeout=16) as r:b=r.read()
   else:raise FileNotFoundError(p)
   a=json.loads(b)
   if a['code']=='50011':throttle(3*(trial+1))
   if a['code']!='0':raise ValueError(str(a['code']))
   rows=a['data']
   if k=='f':
    rows=[[int(r['fundingTime']),float(r['realizedRate'])] for r in rows if START<=int(r['fundingTime'])<END and r['instId']==coin]
    rows.sort()
    assert [t for t,v in rows]==[t for t in range(START,END,M) if t%(8*H)==0]
    assert all(math.isfinite(v) for t,v in rows)
   else:
    step=5*M if k=='v' else M
    assert len(rows)==n
    for j,r in enumerate(rows):
     assert len(r)==(6 if k=='m' else 9) and r[-1]=='1' and int(r[0])==end-(j+1)*step
     o,h,l,c=map(float,r[1:5])
     assert all(math.isfinite(v) for v in (o,h,l,c)) and h>=max(o,c)>=min(o,c)>=l>0
     if k!='m':assert Decimal(r[5])>=0
   emit(p,b)
   return s,k,rows,{'file':name,'source':url,'sha256':sha(b)}
  except Exception as e:
   if not FETCH or p.exists() or trial==2:raise RuntimeError((s,k,end,n,type(e).__name__,str(e)[:120])) from e
   if getattr(e,'code',0)==429:throttle(4*(trial+1))
   else:time.sleep(1+trial)
def find_old():
 suffix=Path('prior/base/prior/frozen/base/archive/frozen/core')
 for d in (ROOT.parent/'archive',ROOT.parent/'baseline/archive',ROOT.parent/'prior/archive',ROOT.parent/'base/archive',ROOT.parent/'../../07-priorities/archive'):
  if (d/suffix/'forward/BTC.json').is_file():return d/suffix
 return None
def verify_old(s,z):
 core=find_old()
 if not core:return False
 w=core/'inputs/wave100'
 m=read(w/f'inputs/main-{s}.json')
 tape=read(w/f'prior/{s}.json')
 fs=read(core/f'forward/{s}.json')
 assert fs['start']==BEGIN and fs['end']==OLD_END
 assert [v[0] for v in tape[-480:]]==list(range(START,BEGIN,M))
 assert m['m'][-480:]==z['m'][:480] and [v[1:6] for v in tape[-480:]]==z['deals'][:480]
 for k in ['m','deals']:assert fs[k]==z[k][480:(OLD_END-START)//M]
 assert [r for r in m['f'] if r[0]>=START]+fs['f']==[r for r in z['f'] if r[0]<OLD_END]
 return True
def main():
 if FETCH:RAW.mkdir(exist_ok=True)
 data={s:{k:[] for k in PATHS} for s in COINS}
 manifest=[]
 with ThreadPoolExecutor(max_workers=8) as pool:
  calls={pool.submit(get,*p):p for p in jobs()}
  for i,f in enumerate(as_completed(calls),1):
   s,k,rows,meta=f.result()
   data[s][k].extend(rows)
   manifest.append(meta)
   if i%50==0:print('read',i,len(calls),flush=True)
 emit(ROOT/'sources.json',packed(sorted(manifest,key=lambda z:z['file'])))
 for s,x in data.items():
  for k in ('d','m','v'):
   x[k].sort(key=lambda v:int(v[0]))
   assert [int(v[0]) for v in x[k]]==list(range(START,END,5*M if k=='v' else M))
  for j,v in enumerate(x['v']):
   batch=x['d'][j*5:j*5+5]
   assert sum(Decimal(r[5]) for r in batch)==Decimal(v[5])
   assert [Decimal(batch[0][1]),max(Decimal(r[2]) for r in batch),min(Decimal(r[3]) for r in batch),Decimal(batch[-1][4])]==list(map(Decimal,v[1:5]))
  z=dict(start=START,end=END,m=[list(map(float,r[1:5])) for r in x['m']],deals=[list(map(float,r[1:6])) for r in x['d']],f=x['f'])
  verified=verify_old(s,z)
  if FETCH:assert verified
  b=packed(z)
  emit(ROOT/(s+'.json'),b)
  print('PASS',s,fmt(START),fmt(END),len(z['m']),len(z['deals']),len(x['v']),len(z['f']),'reference-overlap',2580 if verified else 'not included',len(b),sha(b))
if __name__=='__main__':main()
