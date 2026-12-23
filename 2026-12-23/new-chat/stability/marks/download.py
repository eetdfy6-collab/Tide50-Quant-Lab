"""Download only completed OKX public candles. Cached, bounded, restartable."""
import json,datetime as dt,time,urllib.parse as up,subprocess as sp,threading,concurrent.futures as cf,sys,math
from pathlib import Path
base=Path(__file__).resolve().parent
p=base/'pages';p.mkdir(exist_ok=True)
M=60000;H=60*M;D=24*H
lo=int(dt.datetime.fromisoformat("2026-07-01T00:00:00+08:00").timestamp()*1000);hi=lo+31*D
first=lo-8*H
guard=threading.Lock();allow=0
stop=threading.Event()
coins=['BTC','ETH','SOL','XRP','BNB']
url_base='https://www.okx.com/api/v5/market/history-mark-price-candles'
def check(seq,end,n,span):
 assert len(seq)==n,len(seq)
 for j,row in enumerate(seq):
  assert int(row[0])==end-span*(j+1) and row[-1]=='1'
  o,h,l,c=map(float,row[1:5])
  assert 0<l<=min(o,c)<=max(o,c)<=h and math.isfinite(h)
def page_name(job):
 coin,bar,end,n=job
 return p/f'{coin}-{bar}-{end}.json'
def fetch(job):
 global allow
 coin,bar,end,n=job
 dest=page_name(job);span=M if bar=='1m' else H
 if dest.exists():check(json.loads(dest.read_text()),end,n,span);return True
 url=url_base+'?'+up.urlencode({'instId':coin+'-USDT-SWAP','after':end,'limit':n,'bar':bar})
 for i in range(5):
  with guard:
   if stop.is_set():return False
   time.sleep(max(0,allow-time.monotonic()));allow=time.monotonic()+.132
  res=sp.run(['curl.exe','-sS','--connect-timeout','6','--max-time','15','-w','\n%{http_code}',url],capture_output=True)
  body,_,status=res.stdout.rpartition(b'\n')
  if status in [b'403',b'451',b'418']:stop.set();raise RuntimeError(status)
  if status==b'200':
   a=json.loads(body)
   if a.get('code')=='0' and a.get('data'):
    raw=a['data'];check(raw,end,n,span)
    dest.write_text(json.dumps(raw,separators=(',',':')),encoding='utf8')
    return True
   if a.get('code')!='50011':raise ValueError((a.get('code'),a.get('msg')))
  if status==b'429' or status==b'200':
   print('slowdown',status,flush=True)
   with guard:allow=max(allow,time.monotonic()+10*2**i)
  time.sleep(2**i)
 return False
jobs=[(s,'1H',lo,100) for s in coins]
jobs+=[(s,'1m',t,min(300,(t-first)//M)) for t in range(hi,first,-300*M) for s in coins]
def safe(job):
 try:return fetch(job)
 except Exception as e:
  print(job,str(e)[:120],flush=True)
  return False
if __name__=='__main__':
 with cf.ThreadPoolExecutor(7) as pool:
  bad=[]
  for i,b in enumerate(pool.map(safe,jobs)):
   if not b:bad.append(jobs[i])
   if (i+1)%100==0:print('complete',i+1,flush=True)
 print('failed',len(bad),bad[:5],flush=True)
 assert not bad
 for s in coins:
  d={}
  for k,bar,span,start,count in [('m','1m',M,first,(hi-first)//M),('warm','1H',H,lo-100*H,100)]:
   rows=[row for job in jobs if job[:2]==(s,bar) for row in json.loads(page_name(job).read_text())][::-1]
   assert len(rows)==count and all(int(row[0])==start+j*span for j,row in enumerate(rows))
   d[k]=[list(map(float,row[1:5])) for row in rows]
  for j in range(8):
   group=d['m'][60*j:60*(j+1)]
   assert [group[0][0],max(v[1] for v in group),min(v[2] for v in group),group[-1][3]]==d['warm'][-8+j]
  (base/f'{s}.json').write_text(json.dumps(d,separators=(',',':')),encoding='utf8')
  print(s,len(d['m']),len(d['warm']),flush=True)
