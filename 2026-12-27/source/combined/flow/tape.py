"""Select dates by frozen signal time only. Retain the exact five-minute CSV lines and day hash."""
from pathlib import Path
import json,csv,io,urllib.request as u,urllib.parse as up,zipfile,gzip,hashlib,sys,datetime as dt,collections,time,concurrent.futures as cf,os
root=Path('flow');base=root/'ticks';base.mkdir(exist_ok=True)
def ts(s):return int(dt.datetime.fromisoformat(s+'+08:00').timestamp()*1000)
dates=collections.defaultdict(list)
for r in csv.DictReader(open('waves/全部试探.csv',encoding='utf-8-sig')):
 if 'E' in r['arms'] and r['g']=='month':
  t=ts(r['at']);day=dt.datetime.fromtimestamp((t-1)/1000,dt.timezone(dt.timedelta(hours=8))).date().isoformat()
  assert t-300000>=ts(day+'T00:00')
  dates[day].append(t)
months=sorted(set(i[:7] for i in dates))
ordered=[d for i in range(32) for m in months for d in sorted(k for k in dates if k.startswith(m))[i:i+1]]
sha=lambda b:hashlib.sha256(b).hexdigest()
def get(url):
 assert url.startswith(('https://static.okx.com/cdn/okex/traderecords/trades/daily/','https://www.okx.com/api/v5/public/market-data-history?'))
 with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as r:
  b=r.read(110*1024*1024);assert 0<len(b)<110*1024*1024
  return b
def store(p,b):
 tmp=p.with_suffix('.tmp');tmp.write_bytes(b);assert tmp.read_bytes()==b;tmp.replace(p)
def index(m):
 path=base/(m+'.index')
 if not path.exists():
  a=[ts(d+'T00:00') for d in dates if d.startswith(m)]
  url='https://www.okx.com/api/v5/public/market-data-history?'+up.urlencode(dict(module=1,instType='SWAP',instFamilyList='BTC-USDT',dateAggrType='daily',begin=min(a),end=max(a)))
  b=get(url);assert json.loads(b)['code']=='0';store(path,b)
  time.sleep(.26)
 result={}
 for item in json.loads(path.read_bytes())['data'][0]['details']:
  for j in item['groupDetails']:
   if j['filename'].startswith('BTC-USDT-SWAP-trades-'):
    d=j['filename'][-14:-4]
    assert j['filename']=='BTC-USDT-SWAP-trades-'+d+'.zip' and j['filename'] in j['url']
    result[d]=j['url']
 return result
def pull(d):
 p=base/(d+'.json')
 if p.exists():return 'cached'
 if d not in urls:return 'no URL '+d
 url=urls[d];st=time.monotonic()
 b=get(url);t0=ts(d+'T00:00')
 target={v:[] for v in dates[d]}
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert len(z.infolist())==1 and z.infolist()[0].file_size<900000000
  with z.open(z.infolist()[0]) as f:
   head=f.readline().decode('utf-8-sig').strip()
   assert head.split(',')[:6]==['instrument_name','trade_id','side','price','size','created_time'],head
   start=last=None;rows=0
   for line in f:
    at=int(line.split(b',',6)[5]);end=(at//300000+1)*300000
    if start is None:start=at
    last=at;rows+=1
    if end in target:target[end].append(line)
 info=dict(date=d,url=url,bytes=len(b),hash=sha(b),rows=rows,first=start,last=last,header=head,segments={})
 for v,lines in target.items():
  assert lines,(d,v);s=b''.join(lines)
  store(base/(str(v)+'.gz'),gzip.compress(s,compresslevel=3,mtime=0))
  info['segments'][v]=[len(lines),sha(s)]
 store(p,json.dumps(info,sort_keys=True).encode())
 return f'{d} {rows} {len(b)} {time.monotonic()-st:.2f}s'
if __name__=='__main__':
 urls={}
 for m in months:
  try:urls.update(index(m))
  except Exception as e: print('index',m,repr(e))
 limit=int(sys.argv[1]) if len(sys.argv)>1 else len(dates)
 print('dates',len(dates),'urls',len(urls),'limit',limit,flush=True)
 with cf.ThreadPoolExecutor(5) as ex:
  todo={ex.submit(pull,d):d for d in ordered[:limit] if not (base/(d+'.json')).exists()}
  for i,f in enumerate(cf.as_completed(todo)):
   try:print(i+1,f.result(),flush=True)
   except Exception as e:print('failed',todo[f],repr(e),flush=True)
 print('saved',len(list(base.glob('*.json'))))
