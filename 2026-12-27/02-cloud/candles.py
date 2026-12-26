import json,time,datetime,sys,urllib.request as uw,urllib.parse as up
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
M=60000
here=Path(__file__).resolve().parent
base=here/'minutes';base.mkdir(exist_ok=True)
latest=json.loads(sorted((here/'snapshots').glob('*.json'))[-1].read_bytes())
a=latest['ledger'][0]['signal']
b=latest['last']//M*M
def get(req):
 kind,left,right=req
 step=(right-left)//M
 file=base/f'{kind}-{left}-{right}.json'
 route='market/history-mark-price-candles' if kind=='m' else 'market/history-candles'
 url='https://www.okx.com/api/v5/'+route+'?'+up.urlencode(dict(instId='BTC-USDT-SWAP',after=right,limit=step,bar='1m'))
 for i in range(3):
  try:
   if file.exists():raw=file.read_bytes()
   else:
    assert '--fetch' in sys.argv,'cached data missing'
    with uw.urlopen(uw.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=8) as r:raw=r.read()
   data=json.loads(raw);assert data['code']=='0'
   rows=list(reversed(data['data']))
   assert len(rows)==step and all(int(bar[0])==left+j*M and bar[-1]=='1' for j,bar in enumerate(rows))
   for row in rows:
    o,h,l,c=map(float,row[1:5])
    assert 0<l<=min(o,c)<=max(o,c)<=h
   if not file.exists():file.write_bytes(raw)
   assert file.read_bytes()==raw
   return rows
  except Exception as e:
   if i==2 or '--fetch' not in sys.argv:raise
   time.sleep(i+1)
cache={}
for k,n in [('m',100),('t',300)]:
 jobs=[(k,u,min(b,u+n*M)) for u in range(a,b,n*M)]
 with ThreadPoolExecutor(max_workers=3) as ex:
  rows=[bar for group in ex.map(get,jobs) for bar in group]
 cache[k]=rows
 assert [int(v[0]) for v in rows]==list(range(a,b,M))
last=base/'checked.json'
last.write_bytes(json.dumps(dict(begin=a,end=b,**cache),separators=(',',':')).encode())
assert len(json.loads(last.read_bytes())['m'])==(b-a)//M
print('PASS BTC',a,b,(b-a)//M,'complete mark and trade pairs')
