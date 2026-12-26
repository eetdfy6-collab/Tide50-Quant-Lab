import sys,json,time,urllib.request as uw,urllib.parse as up
from pathlib import Path
root=Path(__file__).resolve().parent
d=json.loads((root/'sanitized.json').read_text(encoding='utf8'))
M=60000;H=60*M;Q=15*M
start=(d['start']//Q+1)*Q
last=d['signalClose']
data={}
for sym in ['BTC','ETH']:
 x=data[sym+'USDT']={}
 for label,kind,unit,n,vol in [('rows','15m',Q,32,False),('hours','1H',H,100,False),('vol','15m',Q,21,True)]:
  until=last//unit*unit
  since=start//unit*unit-n*unit
  x[label]=[]
  while until>since:
   count=min((until-since)//unit,100)
   args=dict(instId=sym+'-USDT-SWAP',bar=kind,after=until,limit=count)
   for endpoint in (['candles','history-candles'] if vol else ['mark-price-candles','history-mark-price-candles']):
    url='https://www.okx.com/api/v5/market/'+endpoint+'?'+up.urlencode(args)
    try:
     time.sleep(.3)
     with uw.urlopen(uw.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=8) as res:
      r=json.load(res)
     assert r['code']=='0' and len(r['data'])==count
     assert all(int(a[0])==until-(i+1)*unit and a[-1]=='1' for i,a in enumerate(r['data']))
     batch=[[int(a[0]),*map(float,a[5:6] if vol else a[1:5])] for a in r['data'][::-1]]
     break
    except Exception as e: print(sym,label,endpoint,type(e).__name__)
   else:raise ValueError(label)
   x[label]=batch+x[label]
   until-=count*unit
  assert [a[0] for a in x[label]]==list(range(since,last//unit*unit,unit))
  print(sym,label,len(x[label]),flush=True)
 for t,o,h,l,c in x['hours']:
  if t<x['rows'][0][0]:continue
  q=[r for r in x['rows'] if t<=r[0]<t+H]
  assert len(q)==4 and [o,h,l,c]==[q[0][1],max(v[2] for v in q),min(v[3] for v in q),q[-1][4]]
p=root/'candles.json'
if not p.exists():p.write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
assert json.loads(p.read_text(encoding='utf8'))==data
print('PASS candles',p.stat().st_size)
