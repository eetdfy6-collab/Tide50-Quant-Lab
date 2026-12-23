import json, csv, subprocess as sp, time, threading, io, zipfile, concurrent.futures as cf
from pathlib import Path
from datetime import datetime, timezone, timedelta
S=['BTC','ETH','BNB','SOL','XRP']
M=60000
lo=1790784000000
hi=1797955200000+600*M
day=1797868800000
lock=threading.Lock()
next_time=0
def download(url):
 global next_time
 for i in range(4):
  with lock:
   time.sleep(max(0,next_time-time.monotonic()))
   next_time=time.monotonic()+0.20
  res=sp.run(['curl.exe','-sS','--connect-timeout','6','--max-time','18','-w','\n%{http_code}',url],capture_output=True)
  b,sep,st=res.stdout.rpartition(b'\n')
  if st==b'200':return b
  if st in (b'403',b'451',b'418'):raise RuntimeError(st)
  if st==b'429':
   with lock:next_time=max(next_time,time.monotonic()+10*(2**i))
  time.sleep(2**i)
 raise RuntimeError((url, res.stderr[:100]))
def get(x):
 try:
  if isinstance(x,dict):
   name=x['filename'];url=x['url']
   assert url.startswith('https://static.okx.com/cdn/okex/traderecords/candlesticks/daily/') and name.split('-')[0] in S and Path(name).name==name
   dest=Path(name.replace('.zip','.csv'))
   if dest.exists():return
   z=zipfile.ZipFile(io.BytesIO(download(url)))
   assert len(z.namelist())==1
   b=z.read(z.namelist()[0])
   assert len(b.splitlines())==1441, (len(b.splitlines()),name)
   dest.write_bytes(b)
  else:
   s,t=x;limit=min((t-day)//M,300)
   dest=Path(f'{s}-tail-{t}.json')
   if dest.exists():return
   url=f'https://www.okx.com/api/v5/market/history-candles?instId={s}-USDT-SWAP&bar=1m&after={t}&limit={limit}'
   r=json.loads(download(url))
   assert r['code']=='0' and len(r['data'])==limit,str(r)[:160]
   for j,row in enumerate(r['data']):
    assert int(row[0])==t-(j+1)*M and row[-1]=='1'
   dest.write_text(json.dumps(r['data']))
 except Exception as e:
  print(str(x)[:75],str(e)[:170],flush=True);return False
jobs=[i for n in [0,10,20] for d in json.loads(Path(f'daily-index-{n}.json').read_bytes())['data'][0]['details'] for i in d['groupDetails']]
assert len(jobs)==105
jobs+=[(s,t) for t in range(hi,day,-300*M) for s in S]
if __name__=='__main__':
 with cf.ThreadPoolExecutor(7) as pool:
  rv=list(pool.map(get,jobs))
 print('complete',len(jobs)-rv.count(False),'failed',rv.count(False))

