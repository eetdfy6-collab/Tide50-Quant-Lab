import time,datetime as dt,json,urllib.parse as up,urllib.request as u
from pathlib import Path
root=Path(__file__).resolve().parent
H=3600000
start=int(dt.datetime.fromisoformat("2026-12-01T00:00:00+08:00").timestamp()*1000)
end=int(dt.datetime.fromisoformat("2026-12-23T10:00:00+08:00").timestamp()*1000)
for s in ['BTC','ETH','SOL','XRP','BNB']:
 file=root/(s+'-dec-hours.json')
 if file.exists():continue
 until=end;data=[]
 while until>start:
  query=up.urlencode(dict(instId=s+'-USDT-SWAP',bar='1H',after=until,limit=100))
  with u.urlopen(u.Request('https://www.okx.com/api/v5/market/history-mark-price-candles?'+query,headers={'User-Agent':'Tide50PaperResearch/1.0'}),timeout=9) as response:
   body=json.load(response)
  assert body['code']=='0' and body['data']
  for r in body['data']:
   assert int(r[0])==until-H and r[5]=='1'
   t=int(r[0]);o,h,l,c=map(float,r[1:5]);assert 0<l<=min(o,c)<=max(o,c)<=h
   if t>=start:data.append([t,o,h,l,c])
   until=t
  time.sleep(.22)
 assert len(data)==(end-start)//H
 file.write_text(json.dumps(data[::-1]),encoding='utf8')
 print(s,len(data),data[-1],data[0],flush=True)