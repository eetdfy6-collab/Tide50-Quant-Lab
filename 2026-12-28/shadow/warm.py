from public_feed import *
import math,threading,concurrent.futures
def dump(file,obj):
 tmp=file.with_suffix('.tmp')
 tmp.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf8');tmp.replace(file)
def bars(a,end,step,n,vol=False):
 b=sorted([[int(r[0]),*map(float,r[1:6 if vol else 5])]for r in a if r[-1]=='1'and int(r[0])<end])[-n:]
 if len(b)!=n:raise ValueError('missing closed candles')
 for j,r in enumerate(b):
  if not (r[0]==end-(n-j)*step and all(math.isfinite(i)for i in r)and 0<r[3]<=min(r[1],r[4])and max(r[1],r[4])<=r[2] and (not vol or r[5]>=0)):raise ValueError('bad candles')
 return b
def complete(end,n=100):
 a,ms=fetch('market/history-mark-price-candles','ETH',bar='1m',after=end,limit=n)
 return bars(a,end,M,n)
if __name__=='__main__':
 base=timestamp()//(15*M)*(15*M)-15*M
 lock=threading.Lock();next_at=0
 def one(end):
  global next_at
  for j in range(4):
   try:
    with lock:
     time.sleep(max(0,next_at-time.monotonic()));next_at=time.monotonic()+.17
    return complete(end)
   except Exception:
    if j==3:raise
    time.sleep(1+3*j)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
  a=[r for g in pool.map(one,range(base-46100*M,base+1,100*M))for r in g]
 assert len(a)==46200 and all(a[j][0]==a[0][0]+j*M for j in range(len(a)))
 dump(P/'warm.json',a);print(len(a),stamp(a[0][0]),stamp(a[-1][0]))
