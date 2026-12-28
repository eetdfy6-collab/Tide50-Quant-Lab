from tickget import *
for s in ('BTC','ETH'):
 a=s+'-USDT-SWAP-fundingrates-2022-09.zip'
 with u.urlopen(u.Request("https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202209/"+a+"?v=1001",headers={'User-Agent':'Mozilla/5.0'}),timeout=18)as h: b=h.read()
 (w/a).write_bytes(b)
 with zipfile.ZipFile(w/a)as z:print(z.read(z.namelist()[0])[-71:],flush=True)
for a in [('ETH','2025-08-20'),('BTC','2025-05-01')]:get(*a)
