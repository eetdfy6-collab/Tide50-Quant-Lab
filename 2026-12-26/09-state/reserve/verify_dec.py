"""Read-only audit for the December 2024 reserve. --record creates the original manifest once."""
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
import argparse, json, math, sys
R=Path(__file__).resolve().parent
M=60000; H=60*M; T=1732982400000; START=T-8*H; END=T+31*24*H
p=argparse.ArgumentParser()
p.add_argument('--jan',type=Path,default=R.parent/'jan')
p.add_argument('--record',action='store_true')
a=p.parse_args()
def sha(p):return sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def require(test,err):
 if not test:raise ValueError(str(err))
def manifest():
 q=R/'raw'
 files={}
 for f in sorted(q.iterdir()):
  n=f.name
  if n=='monthly-funding.json':url='https://www.okx.com/api/v5/public/market-data-history?'+urlencode(dict(module=3,instType='SWAP',instFamilyList='BTC-USDT,ETH-USDT',dateAggrType='monthly',begin=1730419200000,end=1736553600000))
  elif n.endswith('.zip'):
   url=next(g['url'] for item in load(q/'monthly-funding.json')['data'][0]['details'] for g in item['groupDetails'] if g['filename']==n)
   require(url.startswith('https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/') and url.endswith('?v=1001'),n)
  else:
   s,k,end,limit=f.stem.split('-')
   require(s in ('BTC','ETH') and k in ('w','d','m','v') and f.suffix=='.json',n)
   cat='history-mark-price-candles' if k in ('m','w') else 'history-candles'
   url='https://www.okx.com/api/v5/market/'+cat+'?'+urlencode(dict(instId=s+'-USDT-SWAP',after=end,limit=limit,bar={'w':'1H','v':'5m'}.get(k,'1m')))
  files[n]=[sha(f),url]
 require(len(files)==2*(1+452+151+31)+7,len(files))
 return files
def candle(r,k):
 require(len(r)==k and all(map(math.isfinite,r)) and 0<r[2]<=min(r[0],r[3])<=max(r[0],r[3])<=r[1] and (k==4 or r[4]>=0),'bad OHLC / volume')
def hour(rows):
 require(len(rows)==60,'hour length')
 return [rows[0][0],max(r[1] for r in rows),min(r[2] for r in rows),rows[-1][3]]
hashes={}
for s in ('BTC','ETH'):
 path=R/(s+'.json');jp=a.jan/path.name;d=load(path);j=load(jp)
 hashes[path.name]=sha(path);hashes['jan/'+path.name]=sha(jp)
 require(d['start']==START and d['end']==END and d['end']-j['start']==8*H,'calendar or overlap')
 require(len(d['warm'])==100 and len(d['m'])==len(d['deals'])==(END-START)//M,'length')
 for k,size in [('warm',4),('m',4),('deals',5)]:
  for row in d[k]:candle(row,size)
 require([v[0] for v in d['f']]==list(range(START,END+1,8*H)) and all(math.isfinite(v[1]) for v in d['f']),'funding clock')
 require(d['f'][-2:]==j['f'][:2],'funding overlap')
 for k in ('m','deals'):require(d[k][-480:]==j[k][:480],k+' overlap')
 require([hour(d['m'][i:i+60]) for i in range(0,480,60)]==d['warm'][-8:],'hour warmup')
 require([hour(d['m'][i:i+60]) for i in range(len(d['m'])-6000,len(d['m']),60)]==j['warm'],'100 hours overlap')
 print('PASS',s,len(d['m']),len(d['deals']),len(d['warm']),len(d['f']),'overlap 480m+100h+2f',path.stat().st_size,hashes[path.name])
file=R/'sources.json'
if a.record:
 b=json.dumps({'data':hashes,'public':manifest()},separators=(',',':'),sort_keys=True).encode()
 if not file.exists():
  with file.open('xb') as f:f.write(b)
 require(file.read_bytes()==b,'source conflict')
src=load(file)
require(src['data']==hashes,'data hash')
if (R/'raw'/'monthly-funding.json').exists():require(src['public']==manifest(),'raw hash')
print('PASS December archive',len(src['public']),'sources',sha(file))
