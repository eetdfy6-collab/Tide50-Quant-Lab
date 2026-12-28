import urllib.request as u,datetime as dt,urllib.parse as up,json,concurrent.futures as cf
tz=dt.timezone(dt.timedelta(hours=8))
def check(t):
 a,k,bar=t;symbol,s=a.split(' ',1);v=int(dt.datetime.fromisoformat(s).replace(tzinfo=tz).timestamp()*1000)
 url='https://www.okx.com/api/v5/market/history-'+('mark-price-'if k=='m'else'')+'candles?'+up.urlencode(dict(instId=symbol+'-USDT-SWAP',bar=bar,after=v,limit=100))
 try:
  with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=12)as h:r=json.load(h)
  ar=r['data'];return [a,k,bar,len(ar),str(ar[0])[:75]if ar else '-']
 except Exception as e:return str(e)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(3)as pool:
  for i in pool.map(check,[(d,k,b)for d in ['ETH 2025-08-29 20:31','BTC 2025-11-21 20:46','ETH 2023-03-10 20:26']for k,b in [('m','1s'),('t','1s'),('m','1m')]]):print(i)
