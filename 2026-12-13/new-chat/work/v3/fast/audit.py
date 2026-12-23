import json,urllib.request,datetime as dt
from pathlib import Path
folder=Path(__file__).parent
d=json.loads((folder/'../before-fast/snapshot.json').read_text())
for num,r in enumerate(d['accounts']['breakout']['ledger'][::2]):
 t=r[0]//300000*300000
 o={}
 for gran,span in [('5m',300000),('1H',3600000)]:
  stop=t//span*span
  url='https://www.okx.com/api/v5/market/history-mark-price-candles?instId='+r[1][:-4]+'-USDT-SWAP&bar='+gran+'&after='+str(stop)+'&limit=100'
  data=json.load(urllib.request.urlopen(url,timeout=14))
  bars=[[int(x[0]),*map(float,x[1:5])] for x in data['data'][::-1] if x[5]=='1']
  assert len(bars)==100 and all(b[0]==stop-(100-i)*span for i,b in enumerate(bars))
  o[gran]=bars
 print(num,r[1],o['5m'][-1],r[4])
 (folder/f'entry{num}.json').write_text(json.dumps(o))
