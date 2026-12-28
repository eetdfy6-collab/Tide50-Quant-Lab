from pathlib import Path
import time, json,urllib.request as req,urllib.parse as up,datetime as dt,sys
P=Path(__file__).resolve().parent
M=60000
def timestamp():return time.time_ns()//1000000
def stamp(t):return dt.datetime.fromtimestamp(t/1000,dt.timezone(dt.timedelta(hours=8))).isoformat(timespec='seconds')
def fetch(path,s=None,**args):
 assert path in ('public/time','public/instruments','market/books','public/mark-price','market/history-mark-price-candles','market/mark-price-candles','market/candles','public/funding-rate-history')
 if s:
  assert s in ('BTC','ETH')
  args={'instId':s+'-USDT-SWAP',**args}
 u='https://www.okx.com/api/v5/'+path+('?'+up.urlencode(args) if args else '')
 t0=timestamp()
 with req.urlopen(req.Request(u,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json','Cache-Control':'no-cache'}),timeout=9)as h:
  data=json.loads(h.read())
 if data['code']!='0' or not data.get('data'):raise ValueError(path+' '+data['code'])
 return data['data'],timestamp()-t0
if __name__=='__main__':
 for path,s,k in [('public/time',None,{}),('market/books','BTC',{'sz':5}),('public/mark-price','ETH',{'instType':'SWAP'}),('public/instruments','ETH',{'instType':'SWAP'}),('market/mark-price-candles','ETH',{'bar':'1m','limit':5})]:
  try:
   vals,ms=fetch(path,s,**k);a=vals[0];b=int(a[0]if type(a)==list else a.get('ts',timestamp()))
   print(path,ms,stamp(b),timestamp()-b,stamp(timestamp()))
  except Exception as e:print(path,str(e))
