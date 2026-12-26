"""Record public SWAP books only. Never place orders."""
from concurrent.futures import ThreadPoolExecutor
from time import monotonic,sleep,time_ns
from urllib.request import Request,urlopen
from pathlib import Path
from hashlib import sha256
import json,sys
R=Path(__file__).resolve().parent
API="https://www.okx.com/api/v5/"
def now():return time_ns()//1000000
def grab(sym,idx):
    arg=('market/books?instId='+sym+'-USDT-SWAP&sz=20' if idx>=0 else 'public/instruments?instType=SWAP&instId='+sym+'-USDT-SWAP')
    rec={'symbol':sym,'i':idx,'url':API+arg,'start':now()}
    try:
        with urlopen(Request(rec['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=4.5) as resp:
            b=resp.read(500000)
        rec['end']=now()
        z=json.loads(b)
        if z['code']!='0' or not z['data']:raise ValueError(str(z)[:100])
        file=sym+'-'+('spec' if idx<0 else f'{idx:02}')+'.json'
        with (R/'raw'/file).open('xb') as f:f.write(b)
        rec.update(file=file,sha=sha256(b).hexdigest())
    except Exception as e:rec.update(error=str(e)[:150])
    return rec
if __name__=='__main__':
    if '--fetch' not in sys.argv:raise SystemExit('use --fetch in a clean folder')
    (R/'raw').mkdir(exist_ok=True)
    with (R/'records.jsonl').open('x',encoding='utf8') as log,ThreadPoolExecutor(max_workers=2) as pool:
        start=monotonic()
        for i in range(-1,48):
            sleep(max(0,start+(i+1)*5-monotonic()))
            for v in pool.map(lambda s:grab(s,i),('BTC','ETH')):
                print(json.dumps(v),file=log,flush=True)
                if i<=0 or 'error' in v or i%10==0:print(v.get('file', v.get('error')),flush=True)
