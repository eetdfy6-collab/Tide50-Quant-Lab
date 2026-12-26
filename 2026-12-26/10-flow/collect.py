from urllib.request import Request,urlopen
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time,hashlib,json,sys,threading,datetime as dt
R=Path(__file__).resolve().parent/'public'
E=1798285500000;M=60000
dur={'5m':5,'15m':15,'30m':30,'1H':60,'4H':240,'1D':1440}
lock=threading.Lock()
last=0
def call(n,s,p,t):
 global last
 path='contracts/open-interest-history' if n=='oi' else 'taker-volume-contract'
 url='https://www.okx.com/api/v5/rubik/stat/'+path+'?instId='+s+'-USDT-SWAP&period='+p+('&unit=1' if n=='flow' else '')+'&limit=100&end='+str(t)
 f=R/(s+'-'+n+'-'+p+'-'+str(t)+'.json')
 if not f.exists():
  if '--fetch' not in sys.argv:raise ValueError(f)
  for j in range(4):
   try:
    with lock:
     time.sleep(max(0,last+.365-time.monotonic()));last=time.monotonic()
    b=urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=10).read()
    z=json.loads(b);assert z['code']=='0',z['msg']
    with f.open('xb') as fp:fp.write(b)
    break
   except Exception as e:
    if j==3:raise
    time.sleep(2*(j+1))
 b=f.read_bytes();a=json.loads(b);assert a['code']=='0'
 return a['data'],[f.name,url,hashlib.sha256(b).hexdigest()]
def gather(j):
 n,s,p=j;step=dur[p]*M;t=E+(8*3600000 if p=='1D' else 0);target=E-{'5m':9,'15m':20,'30m':34,'1H':80,'4H':245,'1D':740}[p]*86400000
 items={};files=[]
 for i in range(26):
  raw,meta=call(n,s,p,t);files.append(meta)
  if not raw:break
  for z in raw:
   ts=int(z[0])
   if ts+step<=E:
    assert ts not in items or items[ts]==z,(z,items[ts])
    items[ts]=z
  end=min(int(z[0]) for z in raw)
  if end>=t or end<=target or len(raw)<99:break
  t=end
 if not items:print('EMPTY',j,flush=True);return files
 times=sorted(items);fmt=lambda t:str(dt.datetime.fromtimestamp(t/1000,dt.timezone(dt.timedelta(hours=8))))
 gaps=[(b-a)//step for a,b in zip(times,times[1:]) if b-a!=step]
 print(n,s,p,len(items),fmt(times[0]),fmt(times[-1]+step),'gaps',len(gaps),flush=True)
 put(R/(s+'-'+n+'-'+p+'.series'),[items[t] for t in times])
 return files
def put(path,o):
 b=json.dumps(o,separators=(',',':')).encode()
 if '--fetch' in sys.argv and not path.exists():
  with path.open('xb') as fp:fp.write(b)
 assert path.read_bytes()==b,path
if __name__=='__main__':
 if '--fetch' in sys.argv:R.mkdir(exist_ok=True)
 jobs=[(n,s,p) for p in ['5m','1H','4H','1D','15m','30m'] for n in ('flow','oi') for s in ('BTC','ETH')]
 with ThreadPoolExecutor(4) as pool:
  meta=[z for group in pool.map(gather,jobs) for z in group]
 put(R/'sources.json',meta)
 print('PASS public',len(meta))
