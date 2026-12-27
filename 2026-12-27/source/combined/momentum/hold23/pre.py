"""Get public monthly funding rate files. No private access."""
import urllib.request as uw, urllib.parse as up, zipfile, json, csv, io, time, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def grab(url,name):
 file=ROOT/'raw'/name;file.parent.mkdir(exist_ok=True)
 if not file.exists():
  if '--verify' in sys.argv:raise FileNotFoundError(file)
  for j in range(3):
   try:
    time.sleep(.55)
    with uw.urlopen(uw.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=10) as resp: raw=resp.read()
    file.write_bytes(raw)
    break
   except Exception as e:
    if j==2:raise
    time.sleep(max(2,int(getattr(e,"headers",{}).get("Retry-After",0))))
 return file.read_bytes()
def rows():
 url="https://www.okx.com/api/v5/public/market-data-history?"+up.urlencode(dict(module=3,instType="SWAP",instFamilyList="BTC-USDT,ETH-USDT",dateAggrType="monthly",begin=1696118400000,end=1701302400000))
 index=json.loads(grab(url,"earlier-funding.json"))
 for item in index["data"][0]["details"]:
  sym=item["instFamily"]
  assert sym in ('BTC-USDT','ETH-USDT')
  for a in item["groupDetails"]:
   name=a['filename'];url=a['url']
   if not (name.endswith('2023-10.zip') or name.endswith('2023-11.zip')):continue
   assert url.startswith('https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/') and name==Path(name).name and name.startswith(sym)
   with zipfile.ZipFile(io.BytesIO(grab(url,name))) as z:
    assert len(z.infolist())==1 and z.infolist()[0].file_size<300000
    rs=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode('utf-8-sig'))))
    yield sym,rs
if __name__=="__main__":
 for sym,r in rows():print(sym,len(r),r[0],flush=True)

