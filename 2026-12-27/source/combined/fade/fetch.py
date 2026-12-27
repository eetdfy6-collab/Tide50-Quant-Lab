import csv,datetime as dt,concurrent.futures as futures,pathlib,json,sys,gzip,io,zipfile,urllib.request as u,urllib.parse as up,hashlib,time
from collections import defaultdict
folder=pathlib.Path('fade/ticks')
folder.mkdir(exist_ok=True)
tz=dt.timezone(dt.timedelta(hours=8))
def ts(s):return int(dt.datetime.fromisoformat(s).replace(tzinfo=tz).timestamp()*1000)
def digest(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
 if not p.exists():
  tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_bytes(b);assert tmp.read_bytes()==b;tmp.replace(p)
 assert p.read_bytes()==b
def dates():
 days=defaultdict(list)
 with open('regime/逐笔.csv',encoding='utf-8-sig') as f:
  for r in csv.DictReader(f):
   if r['g'] in ['y23','y24','y25','y26','recent'] and r['n']=='U' and r['type']=='fast':
    assert r['s']=='ETHUSDT' and r['d']=='-1'
    days[r['signal'][:10]].append(ts(r['signal']))
 assert sum(map(len,days.values()))==77
 return days
def get(url):
 assert url.startswith('https://static.okx.com/cdn/okex/traderecords/trades/daily/') or url.startswith('https://www.okx.com/api/v5/public/market-data-history?')
 with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as r:
  body=r.read(180*1024*1024)
 assert len(body)<180*1024*1024
 return body
def query(d):
 a=ts(d+' 00:00');p=folder/(d+'.index')
 url='https://www.okx.com/api/v5/public/market-data-history?'+up.urlencode(dict(module=1,instType='SWAP',instFamilyList='ETH-USDT',dateAggrType='daily',begin=a,end=a+86400000))
 if not p.exists():
  b=get(url);assert json.loads(b)['code']=='0';save(p,b)
 return [q['url']for r in json.loads(p.read_bytes())['data'][0]['details']for q in r['groupDetails'] if q['filename']==f'ETH-USDT-SWAP-trades-{d}.zip']
def source(d):
 return 'https://static.okx.com/cdn/okex/traderecords/trades/daily/'+d.replace('-','')+'/ETH-USDT-SWAP-trades-'+d+'.zip?v=1001'
def pull(d):
 file=folder/(d+'.json')
 if file.exists():return
 url=source(d);b=get(url);slots={k:[] for k in days[d]};day=ts(d+' 00:00')
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert len(z.infolist())==1 and z.infolist()[0].file_size<2100000000
  with z.open(z.infolist()[0]) as stream:
   h=stream.readline().decode('utf-8-sig').strip()
   assert h.split(',')[:6]==['instrument_name','trade_id','side','price','size','created_time'],h
   first=last=None;count=0
   for line in stream:
    k=int(line.split(b',',6)[5])
    if first is None:first=k
    last=k;count+=1
    key=k-k%300000
    if key in slots:slots[key].append(line)
 assert day<=first<=last<day+86400000,(first,last,day)
 segments={}
 for stamp,lines in slots.items():
  raw=b''.join(lines);assert raw
  save(folder/(str(stamp)+'.gz'),gzip.compress(raw,compresslevel=2,mtime=0))
  segments[str(stamp)]=[len(lines),digest(raw)]
 save(file,json.dumps(dict(date=d,url=url,hash=digest(b),bytes=len(b),header=h,first=first,last=last,rows=count,segments=segments),sort_keys=True).encode())
 return (d,len(b),count)
if __name__=='__main__':
 days=dates()
 for y in ('2023','2024','2025','2026'):
  d=min(d for d in days if d.startswith(y));print(d,query(d),flush=True);assert source(d) in query(d)
 if '--index' in sys.argv:raise SystemExit()
 work=[d for d in days if not (folder/(d+'.json')).exists()]
 with futures.ThreadPoolExecutor(4) as ex:
  tasks={ex.submit(pull,d):d for d in work}
  for i,f in enumerate(futures.as_completed(tasks)):
   try:print(i+1,f.result(),flush=True)
   except Exception as e:print('error',tasks[f],str(e)[:180],flush=True)
 print('saved',len(list(folder.glob('*.json'))),len(days))
