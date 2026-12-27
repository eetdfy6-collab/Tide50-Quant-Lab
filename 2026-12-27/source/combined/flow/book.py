from lib import *
import gzip,io
from decimal import Decimal
import tape
def reconcile(verify=False):
 data={};rows=[];problems=[];days=[];nums=Counter()
 for d in tape.ordered:
  p=tape.base/(d+'.json')
  if not p.exists():
   problems.append([d,'missing'])
   continue
  a=read(p); assert a['date']==d and a['url'].startswith("https://static.okx.com/cdn/okex/traderecords/trades/daily/") and a['url'].endswith(d+".zip?v=1001")
  assert len(a['hash'])==64 and a['first']>=tape.ts(d+'T00:00') and a['last']<tape.ts(d+'T00:00')+86400000
  assert sorted(map(int,a['segments']))==sorted(tape.dates[d])
  days.append({k:v for k,v in a.items() if k!='segments'})
  for k,(n,digest) in a['segments'].items():
   t=int(k)//60000-start
   raw=gzip.decompress((tape.base/(k+'.gz')).read_bytes())
   assert tape.sha(raw)==digest
   tmp=defaultdict(list);ids=set();prev=0;cnt=Counter()
   for r in csv.reader(io.StringIO(raw.decode())):
    sym,ident,side,price,size,stamp=r[:6]
    assert sym=='BTC-USDT-SWAP' and side in ('buy','sell') and ident not in ids
    ids.add(ident);stamp=int(stamp)
    assert prev<=stamp and int(k)-300000<=stamp<int(k)
    prev=stamp
    q=Decimal(size);assert q>0
    tmp[stamp//60000-start].append([float(price),q])
    cnt[side]+=q
   assert len(ids)==n
   sub=[];ok=True
   for j in range(t-5,t):
    if not tmp[j]:
     ok=False;continue
    prices,qty=zip(*tmp[j]);total=sum(qty)
    diff=max(abs(x-y) for x,y in zip(V[j],[prices[0],max(prices),min(prices),prices[-1]]))
    delta=float(total)-volume[j]
    sub.append(dict(signal=on(t),minute=on(j),trades=len(prices),size=total,volume=volume[j],diff=delta,maxOhlcDiff=diff))
    if diff>1e-7 or abs(delta)>1e-6:ok=False
   if not ok:
    problems.append([on(t),'mismatch',sub])
    nums['mismatch']+=1;rows+=sub;continue
   assert len(sub)==5
   nums['ticks']+=n;nums['minutes']+=5
   data[k]=dict(buy=float(cnt['buy']),sell=float(cnt['sell']),count=n)
   rows+=sub
 print('PASS orderflow',len(days),'days',len(data),'signals',dict(nums),'missing',len(problems),flush=True)
 if problems:print('examples',str([i for i in problems if i[1]!='missing'][:1])[:540])
 if '--dry' not in sys.argv:
  b=json.dumps(data,sort_keys=True).encode()
  if not verify:(out/'book.json').write_bytes(b)
  assert (out/'book.json').read_bytes()==b
  export('逐笔核对',rows);export('逐笔来源',days)
 return data
if __name__=='__main__':reconcile('--check' in sys.argv)
