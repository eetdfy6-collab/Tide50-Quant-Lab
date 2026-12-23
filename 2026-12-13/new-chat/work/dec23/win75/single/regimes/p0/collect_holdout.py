import json,datetime as dt,time,urllib.parse as up,subprocess as sp,threading,concurrent.futures as cf
from pathlib import Path
p=Path(__file__).resolve().parent/'data';p.mkdir(exist_ok=True)
ts=lambda d,h:int(dt.datetime(2026,12,d,h,tzinfo=dt.timezone(dt.timedelta(hours=8))).timestamp()*1000)
end=int(dt.datetime.fromisoformat("2026-10-08T00:00:00+08:00").timestamp()*1000);H=3600000
paths={'warm':'market/history-mark-price-candles','m':'market/history-mark-price-candles','v':'market/history-candles','f':'public/funding-rate-history','oi':'rubik/stat/contracts/open-interest-history','flow':'rubik/stat/taker-volume-contract'}
guard=threading.Lock();allow=0
def fetch(s,k,cursor):
 global allow
 dest=p/f'{s}-{k}-{cursor}.json'
 if dest.exists():return json.loads(dest.read_text())
 q={'instId':s+'-USDT-SWAP'}
 if k=='warm':q.update(bar='1H',after=cursor,limit=100)
 elif k in ['m','v']:q.update(bar='1m' if k=='m' else '5m',after=cursor,limit=300)
 elif k=='f':q.update(limit=100)
 else:q.update(period='1H',end=cursor,begin=cursor-101*H,limit=100)
 url='https://www.okx.com/api/v5/'+paths[k]+'?'+up.urlencode(q)
 for i in range(4):
  with guard:
   time.sleep(max(0,allow-time.monotonic()));allow=time.monotonic()+.38
  res=sp.run(['curl.exe','-sS','--connect-timeout','6','--max-time','12','-w','\n%{http_code}',url],capture_output=True)
  body,_,status=res.stdout.rpartition(b'\n')
  if status in [b'403',b'451',b'418']:raise RuntimeError(status)
  if status==b'200':
   a=json.loads(body)
   if a.get('code')=='0' and a.get('data'):
    data=a['data'];dest.write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    return data
   if a.get('code')!='50011':raise ValueError((a.get('code'),a.get('msg')))
  if status==b'429' or status==b'200':
   with guard:allow=max(allow,time.monotonic()+15*2**i)
  time.sleep(1.5**i)
 raise RuntimeError((k,status,res.stderr[:70]))
def run(s,k):
 try:
  start=end-168*H-{'m':8,'v':8,'warm':100}[k]*H
  rows={};cursor=end-168*H if k=='warm' else end
  if k=='f':
   raw=fetch(s,k,end);out=sorted([[int(r['fundingTime']),float(r['realizedRate'])] for r in raw if int(r['fundingTime'])<end])
   assert out[0][0]<ts(18,0) and end-out[-1][0]<=8*H
  else:
   step={'m':60000,'v':300000}.get(k,H)
   while cursor>start:
    data=fetch(s,k,cursor)
    for r in data:
     t=int(r[0])
     if not start<=t<end:continue
     if k in ('m','v','warm'):assert r[-1]=='1' and float(r[3])>0 and float(r[3])<=min(float(r[1]),float(r[4]))<=max(float(r[1]),float(r[4]))<=float(r[2])
     rows[t]=[t]+list(map(float,r[1:]))
    prev=min(int(r[0]) for r in data)
    assert prev<cursor;cursor=prev
   out=[rows[t] for t in sorted(rows)]
   assert sorted(rows)==list(range(start,(end-168*H if k=='warm' else end),step)),(len(rows),(end-start)//step,sorted(set(range(start,end,step))-set(rows))[:3])
  (p/f'{s}-{k}.json').write_text(json.dumps(out,separators=(',',':')),encoding='utf8')
  print(s,k,len(out),flush=True)
 except Exception as e:print('FAIL',s,k,str(e)[:150],flush=True)
with cf.ThreadPoolExecutor(6) as pool:
 jobs=[pool.submit(run,s,k) for k in ['warm','m','v'] for s in ['BTC','ETH','SOL','XRP','BNB']]
 for j in jobs:j.result()