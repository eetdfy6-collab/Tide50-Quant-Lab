from pathlib import Path
import csv,sys,statistics as st,io,random,collections
root=Path('room')
def save(k,rows):
 stream=io.StringIO(newline='')
 writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
 writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode('utf-8-sig')
 p=root/(k+'.csv')
 if '--check' not in sys.argv:p.write_bytes(data)
 assert p.read_bytes()==data
def get(x):
 if x=='True':return True
 if x=='False':return False
 if not x:return None
 try:return float(x)
 except ValueError:return x
def read(name):
 with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
  return [{k:get(v) for k,v in row.items()} for row in csv.DictReader(f)]
def group(r):return '最近25天' if r['g']=='recent' else '新留出' if r['g']=='jan' else '自然月' if r['g']=='month' else r['start'][:4]
def select(rows,g,n=None):
 return [i for i in rows if (i['start'][:4]==g if g in ('2025','2026') and i['g']=='month' else group(i)==g) and (not n or i['n']==n)]
def total(z,k='net'):return sum(i[k] for i in z)
def wins(z,k='net'):return sum(i[k]>0 for i in z)
def pct(a,b):return 100*a/b if b else None
def boot(xs):
 if len(xs)<2:return [None,None]
 rng=random.Random(2787);n=len(xs)
 a=sorted(sum(rng.choices(xs,k=n))/n for i in range(5000))
 return a[124],a[4874]
def by(a,k):return {i[k]:i for i in a}
ac=read('逐期账户');en=read('新增多单');attempt=read('下单复核');tr=read('完整逐单');signals=read('候选')
groups=['自然月','2025','2026','2024','2023','最近25天','新留出']
codes='DEVABCFLMQabcflmq'
labels={'D':'跳过二试多','E':'全部二试','V':'量价筛选','A':'跌回取消','B':'多等五分钟','C':'等重新站稳','F':'净利润空间','L':'完整止盈空间','M':'过去波幅','Q':'取消＋完整空间'}
def parent(k):return 'D' if k in 'DEV' else 'V' if k.islower() else 'E'
def label(k):return labels[k.upper()]
summary=[];parts=[];changes=[];lost=[];occupy=[];roll=[]
for g in groups:
 aa=select(ac,g);ee=select(en,g);ll=select(attempt,g);tt=select(tr,g)
 if not aa:continue
 part=lambda a,n:[r for r in a if r['n']==n]
 for suff in ('','2'):
  d=by(part(aa,'D'+suff),'start')
  for char in codes:
   n=char+suff
   rows=sorted(part(aa,n),key=lambda r:r['start'])
   p=part(ee,n);a=part(ll,n);book=part(tt,n)
   ref=parent(char)+suff;original=by(part(aa,ref),'start')
   base=part(ee,ref);prior=by(base,'setup');new=by(p,'setup')
   assert len(prior)==len(base) and len(new)==len(p)
   dif=[i['eq']-original[i['start']]['eq'] for i in rows];lo,hi=boot(dif)
   vsD=[i['eq']-d[i['start']]['eq'] for i in rows]
   shared=sorted(prior.keys()&new.keys());removed=sorted(prior.keys()-new.keys());added=sorted(new.keys()-prior.keys())
   rm=-sum(prior[k]['net'] for k in removed);add=sum(new[k]['net'] for k in added)
   same=sum(new[k]['net']-prior[k]['net'] for k in shared)
   alt=sum(dif)-rm-add-same
   assert abs(rm+add+same-total(p)+total(base))<1e-6
   assert abs(total(rows)-total(book))<1e-6
   assert len(book)==total(rows,'count') and wins(book)==total(rows,'win')
   money=sum(i['why']=='主动止盈' for i in p)
   cut=[i for i in p if i['earlyTime']]
   v=dict(g=g,n=n,ref=ref,name=label(char),periods=len(rows),balance=st.mean(i['eq'] for i in rows),total=total(rows),vsRef=st.mean(dif),low=lo,high=hi,better=sum(x>1e-7 for x in dif),worse=sum(x<-1e-7 for x in dif),equal=sum(abs(x)<=1e-7 for x in dif),vsD=st.mean(vsD),trade=len(book),win=wins(book),winPct=pct(wins(book),len(book)),per=total(book)/len(book) if book else None,maxCount=max(i['count'] for i in rows),months40=sum(i['count']>=40 for i in rows),months75=sum(i['count']>0 and 4*i['win']>=3*i['count'] for i in rows),dd=max(i['dd'] for i in rows),held=pct(total(rows,'held'),total(rows,'samples')),worst=min(i['eq'] for i in rows),reb65=st.mean(i['reb'] for i in rows),reb60=st.mean(i['eq']+.6*i['fee'] for i in rows),entries=len(p),green=wins(p),rate=pct(wins(p),len(p)),net=total(p),mean=total(p)/len(p) if p else None,gross=total(p,'gross'),fee=total(p,'fee'),slip=total(p,'slip'),fund=total(p,'fund'),added65=total(p)+.65*total(p,'fee'),tp=money,stops=sum(i['why']=='止损' for i in p),wait=sum(i['outcome']=='wait' for i in a),cancel=sum(i['outcome']=='cancel' for i in a),late=sum(i['delay']==6 for i in p),earlyCases=len(cut),earlyNet=total(p,'earlyNet'),earlyDelta=total(p,'change'),earlyImproved=wins(cut,'change'),earlyWorse=sum(i['change']<0 for i in cut),netHit=sum(i['everNet'] for i in p),shared=len(shared),removed=len(removed),extra=len(added),saved=rm,added=add,retained=same,other=alt)
   summary.append(v)
   for key in sorted(set(new)|set(prior)):
    b=prior.get(key,{});x=new.get(key,{})
    changes.append(dict(g=g,n=n,ref=ref,setup=key,kind='新增' if not b else '取消' if not x else '延后' if b['entry']!=x['entry'] else '保留',before=b.get('net'),after=x.get('net'),delta=x.get('net',0)-b.get('net',0),exit0=b.get('why'),exit1=x.get('why')))
   if char not in 'EV':continue
   for title,ok in [('越过又跌回',lambda i:i['dropped']),('其他',lambda i:not i['dropped']),('上方没有可见高点',lambda i:not i['known']),('连净额都不够',lambda i:i['known'] and not i['netOK']),('够净额但不够原止盈价',lambda i:i['known'] and i['netOK'] and not i['fullOK']),('可见且空间足',lambda i:i['known'] and i['fullOK']),('波幅够',lambda i:i['rangeOK'])]:
    z=[i for i in p if ok(i)]
    parts.append(dict(g=g,n=n,condition=title,num=len(z),wins=wins(z),rate=pct(wins(z),len(z)),net=total(z),mean=total(z)/len(z) if z else None,goal=sum(i['everNet'] for i in z),tp=sum(i['why']=='主动止盈' for i in z)))
   if g in ['2025','2026']:continue
   for i in p:
    if not i['dropped']:continue
    at=i['setup'];b,c=('b','c') if char=='V' else ('B','C')
    b+=suff;c+=suff
    where=[r for r in ll if r['n']==c and r['at']==at and r['outcome']=='wait']
    event=where[0] if where else {}
    delayed=by(part(ee,b),'setup').get(at);back=by(part(ee,c),'setup').get(at)
    reason='账户路径改变或到期'
    if event:
     if event['intervening']:reason='期间另开仓'
     elif event['cl']<=i['K']:reason='收盘仍低于或等于前高'
     elif event['cl']>i['K']+.25*i['atr']:reason='收盘高于追价上限'
     elif event['lateMark']<=i['K']:reason='再度跌回'
     elif not event['trend']:reason='小时趋势已变'
     elif not back:reason='价格或持仓复核未过'
     else:reason='重新买入'
    lost.append(dict(g=g,n=n,signal=at,K=i['K'],close=i['close'],minute1=i['price'],minute5=event.get('cl'),minute6=event.get('lateMark'),upper=i['K']+.25*i['atr'],why=i['why'],peak=i['peakNet'],net=i['net'],waitNet=delayed['net'] if delayed else None,reclaimNet=back['net'] if back else None,reason=reason,roomOK=i['fullOK'],known=i['known']))
for k,z in [('组合结果',summary),('空间分组',parts),('换单对照',changes),('所有跌回',lost),('八笔复核',[i for i in lost if i['g']=='自然月' and i['n']=='V']),('达标即退估算',[i for i in en if i['n'] in ('V','E','V2','E2') and i['earlyTime']])]:save(k,z)
print('PASS breakdown',len(summary),len(lost),len(changes),len(parts))
