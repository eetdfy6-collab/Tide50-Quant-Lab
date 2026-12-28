from warm import *
import subprocess,sqlite3,os,shutil
NODE=shutil.which('node') or 'node'
pairs=('BTC','ETH')
def nowminute():return timestamp()//M*M
def preload(t):
 bar=t//(15*M)*(15*M);hour=t//(60*M)*(60*M)
 prev=P/'cache.json'
 if prev.exists():
  j=json.loads(prev.read_bytes())
  if j['bar']==bar:return j
 warm=json.loads((P/'warm.json').read_bytes())
 while warm[-1][0]<bar-M:
  n=min(100,(bar-warm[-1][0])//M-1);end=warm[-1][0]+(n+1)*M
  warm.extend(complete(end,n))
  if len(warm)>47000:
   warm=warm[-46200:];dump(P/'warm.json',warm)
 assert warm[-1][0]>=bar-M and warm[0][0]<=bar-32*1440*M
 dump(P/'warm.json',warm[-46200:])
 j=dict(bar=bar,rules={},static={})
 for coin in pairs:
  s=coin+'USDT'
  c=fetch('public/instruments',coin,instType='SWAP')[0][0]
  assert c['instId']==coin+'-USDT-SWAP'and c['state']=='live'and c['ctValCcy']==coin and c['ctType']=='linear'
  unit=float(c['ctVal'])*float(c['ctMult'])
  j['rules'][s]=dict(unit=unit,step=float(c['lotSz'])*unit,minqty=float(c['minSz'])*unit,maxqty=float(c['maxMktSz'])*unit,tick=float(c['tickSz']),maxLever=float(c['lever']))
  def get(path,b,end,n,step,v=False):
   a,ms=fetch(path,coin,bar=b,after=end,limit=n)
   return bars(a,end,step*M,n,v)
  path='market/mark-price-candles'
  j['static'][s]=dict(h=get(path,'1H',hour,100,60),q=get(path,'15m',bar,32,15),v=[[row[0],row[5]] for row in get('market/candles','15m',bar,21,15,True)])
 dump(prev,j);return j
def validate(book,mark,t):
 ages=[t-int(i['ts'])for i in (book,mark)]
 if min(ages)<-1500 or max(ages)>8000:raise ValueError('stale market snapshot '+str(ages))
 bid=float(book['bids'][0][0]);ask=float(book['asks'][0][0]);px=float(mark['markPx'])
 if not(0<bid<=ask and px>0 and all(map(math.isfinite,[bid,ask,px]))):raise ValueError('bad quote')
 return ages
def getfeed(t,prev):
 j=preload(t);feed=j['static'];rules=j['rules'];rates=[];timing={}
 for coin in pairs:
  s=coin+'USDT';a=feed[s]
  a['m']=bars(fetch('market/mark-price-candles',coin,bar='1m',after=t,limit=96)[0],t,M,96)
  # Only positions can accrue funding. Use the last fully closed mark minute as settlement proxy.
  opened=[d['positions'][s]['since'] for d in prev.get('accounts',{}).values() if s in d['positions']]
  if opened:
   vals,_=fetch('public/funding-rate-history',coin,limit=20)
   if min(int(z['fundingTime'])for z in vals)>min(opened):raise ValueError('settlement history too short')
   marks={r[0]+M:r[4] for r in a['m']}
   for v in reversed(vals):
    dtm=int(v['fundingTime'])//M*M
    if min(opened)<dtm<=t:
     if dtm not in marks:marks[dtm]=bars(fetch('market/history-mark-price-candles',coin,after=dtm,bar='1m',limit=1)[0],dtm,M,1)[0][4]
     rates.append(dict(s=s,t=dtm,rate=float(v.get('realizedRate')or v['fundingRate']),price=marks[dtm]))
 def get(pair):
  coin,typ=pair
  return fetch('public/mark-price',coin,instType='SWAP') if typ=='mark' else fetch('market/books',coin,sz=5)
 keys=[(c,k)for c in pairs for k in ('mark','book')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:d=dict(zip(keys,pool.map(get,keys)))
 for coin in pairs:
  s=coin+'USDT';a=feed[s]
  (book,),bms=d[coin,'book'];(mark,),mms=d[coin,'mark']
  assert book['asks']and book['bids']and mark['instId']==coin+'-USDT-SWAP'
  age=validate(book,mark,timestamp());unit=rules[s]['unit']
  for side in ['bids','asks']:
   a[side]=[[float(r[0]),float(r[1])*unit]for r in book[side]]
   assert all(v>0 and size>0 for v,size in a[side])
  bid,bs=a['bids'][0];ask,az=a['asks'][0];mid=(bid+ask)/2
  a['quote']=dict(trade=mid,price=float(mark['markPx']),askSize=az,bidSize=bs)
  timing[s]=dict(bookMs=bms,markMs=mms,bookAgeMs=age[0],markAgeMs=age[1],bid=bid,ask=ask,mark=a['quote']['price'],spreadBps=1e4*(ask-bid)/mid)
 return dict(t=t,state=prev,feed=feed,rates=rates,rules=rules,halt=(P/'HALT').exists()),timing
def evaluate(pkt):
 r=subprocess.run([NODE,'logic.mjs'],input=json.dumps(pkt,ensure_ascii=False).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=P,timeout=15)
 if r.returncode:raise ValueError(r.stderr.decode('utf8','replace')[-1100:])
 return json.loads(r.stdout)
def localdb(loc):
 db=sqlite3.connect(loc,timeout=1)
 db.executescript("""
 CREATE TABLE IF NOT EXISTS memory(id integer primary key, obj text not null);
 CREATE TABLE IF NOT EXISTS ticks(t integer primary key, seen integer, details text not null);
 CREATE TABLE IF NOT EXISTS orders(id text primary key, t integer, details text not null);
 CREATE TABLE IF NOT EXISTS problems(seen integer, reason text);
 """)
 return db
def pack(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def load(db):
 r=db.execute('select obj from memory where id=1').fetchone()
 return json.loads(r[0])if r else {}
def store(db,t,res,meta,seen):
 with db:
  db.execute('insert into ticks values(?,?,?)',(t,seen,pack(meta)))
  for a in res['events']:db.execute('insert into orders values(?,?,?)',(a['orderId'],t,pack(a)))
  db.execute('insert or replace into memory values(1,?)',(pack(res['state']),))
def once(db,preview=False):
 t=nowminute();prev=load(db)
 if t<=prev.get('last',0):return 'already'
 start=timestamp();pkt,meta=getfeed(t,prev);res=evaluate(pkt);seen=timestamp()
 if not preview and seen-t>=30000:raise ValueError('minute window expired')
 if preview:dump(P/'example.json',pkt)
 info=dict(at=stamp(t),seen=stamp(seen),cycleMs=seen-start,delayMs=seen-t,quotes=meta,accounts=res['snapshot'],indicators=res['indicators'],gap=res['gap'],fresh=res['fresh'],halt=pkt['halt'],rejections=res.get('rejects',[]),events=res['events'],begin=stamp(res['state']['begin']),stop=stamp(res['state']['begin']+100*1440*M))
 if not preview:
  store(db,t,res,info,seen);dump(P/'latest.json',info)
 return info
if __name__=='__main__'and '--preview'in sys.argv:
 print(pack(once(localdb(':memory:'),True)))
def watch():
 import msvcrt,traceback
 guard=open(P/'collector.lock','a+b');guard.seek(0)
 try:msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
 except OSError:return
 db=localdb(P/'paper.db')
 pid=P/'collector.json'
 dump(pid,dict(pid=os.getpid(),started=stamp(timestamp()),node=NODE))
 failures=0
 at=timestamp()
 stop=load(db).get('begin',at)+100*1440*M
 while not (P/'STOP').exists():
  cur=timestamp()
  if cur>stop+24*60*M:break
  if cur%M<6000 or cur%M>16500:
   time.sleep(min(5,((6000-cur%M)%M)/1000+.1));continue
  try:
   info=once(db);failures=0
   if info!='already'and all(a['complete']for a in info['accounts'].values()):break
  except Exception as err:
   failures+=1
   with db:db.execute('insert into problems values(?,?)',(timestamp(),str(err)[:1300]))
   dump(P/'fault.json',dict(at=stamp(timestamp()),consecutive=failures,reason=str(err)[:1300]))
  until=(cur//M+1)*M+6050
  if failures>=3:until=max(until,timestamp()+min(600,2**min(failures,9))*1000)
  while timestamp()<until and not(P/'STOP').exists():time.sleep(min(4,max(.01,(until-timestamp())/1000)))
 db.close()
 dump(pid,dict(pid=os.getpid(),ended=stamp(timestamp())))
if __name__=='__main__'and '--watch'in sys.argv:watch()
