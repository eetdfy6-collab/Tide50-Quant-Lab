"""Assemble public OKX 1m trades and realized funding. Never requests auth or orders."""
import json, os, math, time, subprocess, csv, threading, io, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
symbols=('BTC','ETH','SOL','XRP','BNB')
minute=60_000
hour=60*minute
stamp=lambda date: int(datetime.fromisoformat(date+'T00:00:00+08:00').timestamp()*1000)
june,lo,hi=map(stamp,['2026-06-01','2026-07-01','2026-08-01'])
lock=threading.Lock()
nexttime=0
def get(url):
 global nexttime
 for i in range(4):
  with lock:
   time.sleep(max(0,nexttime-time.monotonic()))
   nexttime=time.monotonic()+0.26
  res=subprocess.run(['curl.exe','-sS','--connect-timeout','8','--max-time','22','-w','\n%{http_code}',url],capture_output=True)
  raw,_,code=res.stdout.rpartition(b'\n')
  if code==b'200': return raw
  if code in (b'403',b'451',b'418',b'401'):raise RuntimeError(code)
  if code==b'429':
   with lock:nexttime=max(nexttime,time.monotonic()+12*(2**i))
  time.sleep(1.5**i)
 raise RuntimeError((url,code))
def index(module):
 path=Path(f'index-{module}.json')
 url=f'https://www.okx.com/api/v5/public/market-data-history?module={module}&instType=SWAP&instFamilyList=BTC-USDT,ETH-USDT,SOL-USDT,XRP-USDT,BNB-USDT&dateAggrType=monthly&begin={june+8*hour}&end={hi-40*hour}'
 if not path.is_file():path.write_bytes(get(url))
 data=json.loads(path.read_bytes())
 assert data['code']=='0'
 jobs=[item for d in data['data'][0]['details'] for item in d['groupDetails']]
 assert len(jobs)==10
 return jobs
def fetch(j):
 file=j['filename'];url=j['url']
 assert file in allowed and url.startswith('https://static.okx.com/cdn/okex/traderecords/') and url.split('?')[0].endswith('/'+file)
 dest=Path(file).with_suffix('.csv')
 if not dest.exists():
  prev=Path('../../aug/tape')/dest.name
  if file.endswith('2026-07.zip') and prev.is_file():
   dest.write_bytes(prev.read_bytes())
   return
  buf=zipfile.ZipFile(io.BytesIO(get(url)))
  assert len(buf.infolist())==1 and buf.infolist()[0].file_size<30_000_000
  rows=buf.read(buf.infolist()[0])
  dest.write_bytes(rows)
def collect(s):
 name=s+'-USDT-SWAP'
 deals=[];f=[];zero=0
 for month,base in [('06',june),('07',lo)]:
  end=lo if base==june else hi
  with Path(f'{name}-candlesticks-2026-{month}.csv').open(encoding='utf-8-sig',newline='') as fd:
   reader=csv.reader(fd)
   assert next(reader)==['instrument_name','open','high','low','close','vol','vol_ccy','vol_quote','open_time','confirm']
   count=0
   for row in reader:
    t=int(row[8]);assert row[0]==name and t==base+count*minute and row[9]=='1'
    count+=1
    if t<lo-8*hour:continue
    o,h,l,c,v=map(float,row[1:6])
    assert all(math.isfinite(a) for a in (o,h,l,c,v))
    assert 0<l<=min(o,c)<=max(o,c)<=h and v>=0
    assert t==lo-8*hour+len(deals)*minute
    zero+=int(v==0);deals.append([o,h,l,c,v])
   assert count==(end-base)//minute
  with Path(f'{name}-fundingrates-2026-{month}.csv').open(encoding='utf-8-sig',newline='') as fd:
   reader=csv.reader(fd)
   assert next(reader)==['instrument_name','funding_rate','funding_time']
   for row in reader:
    t=int(row[2]);assert row[0]==name and base<=t<end
    if t<lo-24*hour: continue
    rate=float(row[1])
    assert math.isfinite(rate) and t==lo-24*hour+len(f)*8*hour,(s,t,len(f))
    f.append([t,rate])
 assert len(deals)==45120 and len(f)==96
 prev=Path('../../aug/tape')/(s+'.json')
 if prev.is_file():
  old=json.loads(prev.read_bytes())
  assert old['deals'][:480]==deals[-480:] and old['f'][:3]==f[-3:]
  print(s, 'overlap confirmed', 480,3,flush=True)
 print(s,'zeros (warm, july)',sum(v[4]==0 for v in deals[:480]),sum(v[4]==0 for v in deals[480:]))
 dest=Path(s+'.json')
 dest.write_text(json.dumps({'deals':deals,'f':f},allow_nan=False,separators=(',',':')), encoding='utf8')
 print(s, len(deals),len(f),'zero_volume',zero,flush=True)
if __name__=='__main__':
 allowed={f'{s}-USDT-SWAP-{typ}-2026-{mo}.zip' for s in symbols for typ in ('candlesticks','fundingrates') for mo in ('06','07')}
 jobs=index(2)+index(3)
 assert {j['filename'] for j in jobs}==allowed
 with ThreadPoolExecutor(6) as pool: list(pool.map(fetch,jobs))
 for s in symbols: collect(s)

