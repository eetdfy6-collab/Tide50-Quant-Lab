from pathlib import Path
import hashlib,zipfile,json,csv,datetime as dt,sys
p=Path(__file__).resolve().parent
M=60000;tz=dt.timezone(dt.timedelta(hours=8))
def ts(s):return int(dt.datetime.fromisoformat(s).replace(tzinfo=tz).timestamp()*1000)
def cn(t):return dt.datetime.fromtimestamp(t/1000,tz).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
def load(n):return json.loads((p/(n+'.json')).read_bytes())
def save(n,r):
 with (p/(n+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  c=csv.DictWriter(f,fieldnames=list(r[0]));c.writeheader();c.writerows(r)
def select():
 return [t for t in load('carry')['trades']if t['g']=='carry'and t['n']=='LGguard' and t['why']=='止损'and abs(t['exitRaw']/t['stop']-1)>=.001]
def extract():
 samples={}
 for t in select():
  symbol=t['s'][:3];start=t['firstTrade'];date=cn(start)[:10];s=f'{symbol}-{date}';f=p/(s+'.zip');end=start+2*M
  rows=[];last=0
  with zipfile.ZipFile(f)as z:
   with z.open(z.namelist()[0])as stream:
    fields=stream.readline().strip().split(b',');assert fields[5]==b'created_time'
    for raw in stream:
     a=raw.split(b',');tm=int(a[5]);assert tm>=last,(last,tm);last=tm
     if tm>=end:break
     if tm<start:continue
     assert a[0].decode()==symbol+'-USDT-SWAP' and a[2] in [b'buy',b'sell']
     rows.append([tm,int(a[1]),float(a[3]),float(a[4]),1 if a[2]==b'buy'else -1])
  assert rows and last>=end and len(set(r[1]for r in rows))==len(rows)
  print(s,len(rows),flush=True)
  samples[s]=dict(hash=hashlib.sha256(f.read_bytes()).hexdigest(),start=start,rows=rows)
 (p/'tape.json').write_text(json.dumps(samples,separators=(',',':')))
def run():
 a=load('tape');b=[];short=select()
 assert len(short)==len(a)==5
 for t in short:
  start=t['firstTrade'];s=t['s'][:3];r=a[s+'-'+cn(start)[:10]]['rows']
  q=t['q'];d=t['d'];unit=.01 if s=='BTC' else .1;qty=abs(q)/unit
  assert all(u[0]<=v[0]for u,v in zip(r,r[1:]))and all(start<=j[0]<start+2*M for j in r)
  touch=next(tm for tm,i,v,x,side in r if d*(v-t['stop'])<=0)
  assert start<=touch<start+M
  if ts(t['exit'])==start+M:assert abs(next(u[2]for u in r if u[0]>=start+M)-t['exitRaw'])<1e-6
  # Compare same side prints, strictly after triggering millisecond. No queue-fill claim.
  for lag in [100,500,1000,2000,5000,10000,30000]:
   left=qty;cost=0
   for tm,i,v,x,side in r:
    if tm<touch+lag or side!=-d:continue
    k=min(left,x);cost+=k*v;left-=k
    if left<1e-9:break
   assert left<1e-9
   px=cost/qty;fill=px*(1-d*.0006)
   assert (tm//(8*3600000))==ts(t['exit'])//(8*3600000)
   net=q*(fill-t['entryPrice'])-.0005*abs(q)*(fill+t['entryPrice'])+t['fund']
   b.append(dict(s=s,entry=t['entry'],stop=t['stop'],originalExit=t['exit'],tradeTouch=cn(touch),earlierMin=(t['firstMark']-start)//M,lagMs=lag,lastMs=tm-touch,qtyContracts=qty,VWAP=px,fill=fill,net=net,base=t['net'],benefit=net-t['net'],baseLossPct=-t['net']*100/t['eq'],lossPct=-net*100/t['eq'],baseGap=(t['exitRaw']/t['stop']-1)*-d*100))
 save('ticks',b)
 for i in b:
  if i['lagMs']==1000:print(i['s'],i['tradeTouch'],i['lastMs'],round(i['baseLossPct'],2),round(i['lossPct'],2),round(i['benefit'],2))
 return b
if __name__=='__main__':
 if '--extract'in sys.argv:extract()
 run()
