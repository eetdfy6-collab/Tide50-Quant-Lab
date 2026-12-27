from pathlib import Path
import gzip,hashlib,json,zipfile,io,csv,sys,urllib.request as req
from decimal import Decimal as D
root=Path('flow/march')
def compare(sym,at):
 p=root/(sym+'-compare.gz')
 url='https://static.okx.com/cdn/okex/traderecords/trades/daily/20230317/'+sym+'-USDT-SWAP-trades-2023-03-17.zip?v=1001'
 if not p.exists():
  assert '--verify' not in sys.argv
  with req.urlopen(req.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=100) as r:b=r.read()
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   with z.open(z.namelist()[0]) as f:
    head=f.readline().decode('utf-8-sig').strip()
    assert head.split(',')[:6]==['instrument_name','trade_id','side','price','size','created_time'],head
    c=b''.join(row for row in f if at<=int(row.split(b',',6)[5])<at+300000)
    assert c
    p.write_bytes(gzip.compress(c,mtime=0))
    p.with_suffix('.txt').write_bytes((url+'\n'+hashlib.sha256(b).hexdigest()+'\n'+hashlib.sha256(c).hexdigest()+'\n').encode())
 data=gzip.decompress(p.read_bytes())
 assert p.with_suffix('.txt').read_text().splitlines()[-1]==hashlib.sha256(data).hexdigest()
 values=list(csv.reader(io.StringIO(data.decode())))
 def get(k):return {int(r[0]):list(map(D,r[1:6])) for f in (root/'raw').glob(sym+'-'+k+'-*.json') for r in json.loads(f.read_bytes())['data'] if at<=int(r[0])<at+300000}
 a=get('d');five=get('v')[at]
 def stats(w):
  x=[D(i[3]) for i in w]
  return [x[0],max(x),min(x),x[-1],sum(D(i[4]) for i in w)]
 b={k:stats([i for i in values if int(i[5])//60000*60000==k]) for k in a if a[k][-1]>0}
 a={k:x for k,x in a.items() if x[-1]>0}
 print(sym,len(values),'ticks=1m',b==a,'ticks=5m',stats(values)==five,'diff',[(k,x,a[k]) for k,x in b.items() if a[k]!=x],flush=True)
 assert all(i[0]==sym+'-USDT-SWAP' for i in values) and (a==b and stats(values)==five)
if __name__=='__main__':
 compare('BTC',1679045100000)
 compare('ETH',1679043000000)
