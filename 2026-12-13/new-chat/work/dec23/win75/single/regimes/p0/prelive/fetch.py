# Only public anonymous data. Local cache uses UTC millisecond keys.
import json,datetime as dt,time,urllib.parse as up,subprocess as sp,threading,concurrent.futures as cf,sys
from pathlib import Path
p=Path(__file__).resolve().parent/'september';p.mkdir(exist_ok=True)
M=60000;H=60*M;D=24*H
lo=int(dt.datetime.fromisoformat("2026-09-01T00:00:00+08:00").timestamp()*1000);hi=lo+30*D
paths={'h':'market/history-mark-price-candles','m':'market/history-mark-price-candles','tick':'market/history-candles','f':'public/funding-rate-history'}
guard=threading.Lock();allow=0
def fetch(job):
 global allow
 s,k,end,limit=job
 dest=p/f'{s}-{k}-{end}.json'
 if dest.exists():return True
 q={'instId':s+'-USDT-SWAP','after':end,'limit':limit}
 if k!='f':q.update(bar='1H' if k=='h' else '1m')
 url='https://www.okx.com/api/v5/'+paths[k]+'?'+up.urlencode(q)
 for i in range(4):
  with guard:
   time.sleep(max(0,allow-time.monotonic()));allow=time.monotonic()+.165
  res=sp.run(['curl.exe','-sS','--connect-timeout','6','--max-time','15','-w','\n%{http_code}',url],capture_output=True)
  body,_,status=res.stdout.rpartition(b'\n')
  if status in [b'403',b'451',b'418']:raise RuntimeError(status)
  if status==b'200':
   a=json.loads(body)
   if a.get('code')=='0' and a.get('data'):
    raw=a['data']
    if k=='f':
     data=sorted([[int(r['fundingTime']),float(r['realizedRate'])] for r in raw])
     assert data[0][0]<=lo-9*H and hi-data[-1][0]<=8*H and data[-1][0]<hi
    else:
     span=H if k=='h' else M
     data=[]
     for j,r in enumerate(raw):
      assert int(r[0])==end-span*(j+1) and r[-1]=='1'
      t=int(r[0]);o,h,l,c=map(float,r[1:5]);assert 0<l<=min(o,c)<=max(o,c)<=h
      data.append([t,o,h,l,c]+([float(r[5])] if k=='tick' else []))
     assert len(data)==limit,len(data)
    dest.write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    return True
   if a.get('code')!='50011':raise ValueError((a.get('code'),a.get('msg')))
  if status==b'429' or status==b'200':
   with guard:allow=max(allow,time.monotonic()+20*2**i)
  time.sleep(2**i)
 return False
S=['BTC','ETH','SOL','XRP','BNB']
jobs=[(s,k,hi if k=='f' else lo,400 if k=='f' else 100) for s in S for k in ('f','h')]
jobs+=[(s,k,t,300) for t in range(hi,lo,-300*M) for k in ('tick','m') for s in S]
jobs+=[(s,k,lo,300) for s in S for k in ('tick','m')]
def safe(job):
 try:return fetch(job)
 except Exception as e:
  print(job,str(e)[:120],flush=True)
  return False
with cf.ThreadPoolExecutor(7) as pool:
 bad=[]
 for i,b in enumerate(pool.map(safe,jobs)):
  if not b:bad.append(jobs[i])
  if (i+1)%200==0:print('complete',i+1,flush=True)
print('failed',len(bad),bad[:5],flush=True)