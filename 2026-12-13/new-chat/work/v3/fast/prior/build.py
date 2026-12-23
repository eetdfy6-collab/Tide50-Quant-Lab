import json, time, math, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import threading, hashlib
out=Path(__file__).resolve().parent
cache=out/'pages'
cache.mkdir(exist_ok=True)
syms=['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT']
end=int(datetime.fromisoformat('2026-09-09T00:00:00+08:00').timestamp()*1000)
step=300000
start=end-51*86400000
lock=threading.Lock()
last=0
def save(p,d):
    t=p.with_suffix('.tmp')
    t.write_text(json.dumps(d,separators=(',',':')),encoding='utf8')
    t.replace(p)
def query(s,a,b,kind):
    global last
    p=cache/f'{kind}-{s}-{a}-{b}.json'
    if p.exists():return json.loads(p.read_text())
    args={'symbol':s,'startTime':a,'endTime':b-1,'limit':1000}
    if kind=='markPriceKlines':args['interval']='5m'
    url='https://fapi.binance.com/fapi/v1/'+kind+'?'+urllib.parse.urlencode(args)
    for i in range(5):
        with lock:
            time.sleep(max(.0,last+.24-time.monotonic()))
            last=time.monotonic()
        try:
            with urllib.request.urlopen(url,timeout=18) as f:
                data=json.load(f)
                used=int(f.headers.get('x-mbx-used-weight-1m',0))
            if used>1800:time.sleep(60)
            assert isinstance(data,list)
            save(p,data)
            return data
        except urllib.error.HTTPError as exc:
            if exc.code in (403,451,418) or i>=4:raise
            time.sleep(max(2**i,float(exc.headers.get('Retry-After',0))))
        except Exception:
            if i>=4:raise
            time.sleep(2**i)
def main(s):
    rates=query(s,start,end,'fundingRate')
    assert len(rates)<1000 and all(x['symbol']==s for x in rates)
    fund=[[int(x['fundingTime']),float(x['fundingRate']),float(x['markPrice'])] for x in rates]
    assert all(start<=t<end and math.isfinite(r) and 0<p<math.inf for t,r,p in fund)
    assert all(a[0]<b[0] for a,b in zip(fund,fund[1:]))
    bars=[]
    b=end
    while b>start:
        a=max(start,b-1000*step)
        raw=query(s,a,b,'markPriceKlines')
        assert [r[0] for r in raw]==list(range(a,b,step)),(s,a,b,len(raw))
        assert all(r[6]==r[0]+step-1 for r in raw)
        chunk=[[r[0],*map(float,r[1:5])] for r in raw]
        assert all(0<l<=min(o,c)<=max(o,c)<=h<math.inf for t,o,h,l,c in chunk)
        bars=chunk+bars
        b=a
        if len(bars)==13000:
            save(out/(s+'-recent.json'),dict(bars=bars,funding=[r for r in fund if r[0]>=b]))
            print(s,'recent ok',flush=True)
    assert len(bars)==14688 and all(x[0]==start+i*step for i,x in enumerate(bars))
    save(out/(s+'.json'),dict(bars=bars,funding=fund))
    print(s,len(bars),len(fund),'max interval',(max(b[0]-a[0] for a,b in zip(fund,fund[1:]))/3600000),flush=True)
    return {'bars':len(bars),'funding':len(fund),'sha256':hashlib.sha256((out/(s+'.json')).read_bytes()).hexdigest()}
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=5) as ex:
        stats=dict(zip(syms,ex.map(main,syms)))
    save(out/'manifest.json',dict(start=start,endExclusive=end,step=step,source='https://fapi.binance.com/fapi/v1/',endpoints=['markPriceKlines','fundingRate'],symbols=stats))
