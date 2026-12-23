from pathlib import Path
import urllib.request as u, urllib.parse as pp,concurrent.futures as cf,threading,json,datetime as dt,time,sys
root=Path(__file__).resolve().parent
p=root/'data';p.mkdir(exist_ok=True)
S='BTC ETH BNB SOL XRP'.split()
D=86400000; M=60000; E=1797525600000
end=int(dt.datetime.fromisoformat('2026-12-13T00:00:00+08:00').timestamp()*1000)
start=end-66*D
lock=threading.Lock();last=0
def get(job):
 global last
 s,k,b=job
 path=p/f'{s}-{k}-{b}.json'
 if path.exists():return
 url={'m':'market/history-mark-price-candles','v':'market/history-candles','h':'market/history-mark-price-candles','s':'market/history-mark-price-candles','oi':'rubik/stat/contracts/open-interest-history','flow':'rubik/stat/taker-volume-contract','i':'market/history-index-candles','f':'public/funding-rate-history','r':'public/instruments'}[k]
 q=dict(instId=s+'-USDT'+('' if k=='i' else '-SWAP'))
 if k in ['m','v','s','h','i']:q.update(bar={'m':'1m','h':'1H'}.get(k,'5m'),after=b,limit=300)
 elif k in ['oi','flow']:q.update(period='5m',end=b,begin=b-101*300000,limit=100)
 elif k=='f':q.update(limit=400)
 else:q.update(instType='SWAP')
 uri='https://www.okx.com/api/v5/'+url+'?'+pp.urlencode(q)
 for n in range(5):
  try:
   with lock:
    time.sleep(max(0,last+(.23 if k in ['flow','oi'] else .135)-time.monotonic()));last=time.monotonic()
   with u.urlopen(u.Request(uri,headers={'User-Agent':'TideResearch/1.0'}),timeout=17) as f:doc=json.load(f)
   if doc['code']!='0':raise ValueError(str(doc)[:130])
   a=doc['data']
   if not a and k not in ['oi','flow']:raise ValueError('empty')
   tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(a,separators=(',',':')),encoding='utf8');tmp.replace(path);return
  except Exception as e:
   if n==4 or getattr(e,'code',0) in [403,451,418]:print(job,str(e)[:100],flush=True);return
   time.sleep(2**n)
def batch(jobs):
 jobs=[j for j in jobs if not (p/f'{j[0]}-{j[1]}-{j[2]}.json').exists()]
 print('requests',len(jobs),flush=True)
 with cf.ThreadPoolExecutor(12) as ex:
  for n,_ in enumerate(ex.map(get,jobs)):
   if n%200==199:print(n+1,flush=True)
if __name__=='__main__':
 recent=end-D
 def times(k,lo,hi,span):return [(s,k,b) for b in range(hi,lo,-span*M) for s in S]
 h=E//3600000*3600000
 if sys.argv[1]=='main':
  batch([(s,k,0) for s in S for k in ['f','r']]+times('s',recent,E,1500)+times('h',recent-5*D,h,18000)+times('v',recent,E,1500)+times('m',recent,E,300)+times('i',recent,E,1500))
  batch(times('m',start,E,300)+times('v',start,E,1500))
 else:batch(times('oi',recent,E,500)+times('flow',recent,E,500))

