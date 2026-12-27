from pathlib import Path
import sys,os,io,csv,statistics as st,random
from collections import Counter
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
def read(f):
 def num(x):
  if x in ('True','False'):return x=='True'
  if not x:return None
  try:return float(x)
  except ValueError:return x
 with open(f+'.csv',encoding='utf-8-sig') as file:
  return [{k:num(v)for k,v in r.items()} for r in csv.DictReader(file)]
def export(k,z):
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(dict.fromkeys(n for i in z for n in i)))
 w.writeheader();w.writerows(z);f=Path(k+'.csv');c=b.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:f.write_bytes(c)
 assert f.read_bytes()==c
names={'H':'上轮基准','D':'去掉 BTC 直接多','J':'上轮窄条件','R':'所有回落','S':'只做浅回落','F':'只做较深回落','P':'浅且收盘抬高','V':'浅且抬高缩量','C':'浅且收复关口','A':'较深且前高≥30分钟','B':'较深且前高≥60分钟','I':'较深且前高≥120分钟'}
def tot(z,k='net'):return sum(i[k]for i in z)
def wins(z,k='net'):return sum(i[k]>0 for i in z)
def mean(z,k):return st.mean(i[k] for i in z) if z else None
def group(i):return 'year24' if i['start'].startswith('2024') else i['g']
def sub(z,g):return [i for i in z if group(i)==g]
ac,tr,ev,att=map(read,('逐期余额','交易账本','全部候选','开仓复核'))
acc=[];parts=[];matched=[]
for g in ['month','dev','check','year24','hold23','holdOct','holdNew','recent','last']:
 a=sub(ac,g);t=sub(tr,g);c=sub(ev,g);l=sub(att,g)
 if not a:continue
 for suffix in ['','2']:
  sort=lambda n:sorted((r for r in a if r['n']==n+suffix),key=lambda r:r['start'])
  base=sort('D')
  for n in names:
   p=sort(n);q=[i for i in t if i['n']==n+suffix]
   assert [i['start']for i in p]==[i['start']for i in base]
   assert abs(tot(p)-tot(q))<1e-6 and len(q)==tot(p,'count') and wins(q)==tot(p,'win')
   y=[i for i in q if i['type'] in ('tap','pre')]
   logs=[i for i in l if i['n']==n+suffix]
   ds=[i['eq']-j['eq'] for i,j in zip(p,base)]
   lo=hi=None
   if len(ds)>20:
    rng=random.Random(20261227);u=sorted(sum(rng.choices(ds,k=len(ds)))/len(ds) for j in range(5000))
    lo,hi=u[124],u[4874]
   r=dict(group=g,n=n+suffix,name=names[n],windows=len(p),balance=mean(p,'eq'),vsD=st.mean(ds),lowD=lo,highD=hi,better=sum(x>1e-7 for x in ds),worse=sum(x< -1e-7 for x in ds),median=st.median(i['eq'] for i in p),worst=min(i['eq'] for i in p),dd=max(i['dd'] for i in p),heldPct=100*tot(p,'held')/tot(p,'samples'),positive=wins(p),count=len(q),wins=wins(q),winPct=100*wins(q)/len(q) if q else None,maxCount=max(i['count']for i in p),hit40=sum(i['count']>=40 for i in p),hit75=sum(i['count'] and i['win']*4>=3*i['count']for i in p),net=tot(q),avg=mean(q,'net'),reb65=mean(p,'reb'),reb60=mean(p,'eq')+.6*mean(p,'fee'),omit=(tot(p,'eq')-max(i['eq']for i in p))/(len(p)-1) if len(p)>1 else None,signals=len(logs) if n not in 'HDJ' else None,busy=sum(i['busy'] for i in logs),priceFail=sum(not i['busy'] and i['outcome']!='管理持仓' for i in logs),fills=len(y),green=wins(y),gross=tot(y,'gross'),fee=tot(y,'fee'),slip=tot(y,'slip'),fund=tot(y,'fund'),added=tot(y),addedAvg=mean(y,'net'),added65=tot(y)+.65*tot(y,'fee'),dropBest=tot(y)-max((i['net']for i in y),default=0))
   if logs:assert len(y)+r['busy']+r['priceFail']==len(logs)
   acc.append(r)
   if g=='month' and not suffix:print(n,*[round(r[k],2)for k in 'balance vsD fills green added dd'.split()])
 filters={'全部':lambda i:True,'浅':lambda i:i['shallow'],'较深':lambda i:not i['shallow'],'浅抬高':lambda i:i['shallow'] and i['up'],'浅未抬高':lambda i:i['shallow'] and not i['up'],'浅抬高缩量':lambda i:i['shallow'] and i['up'] and i['dry'],'浅抬高未缩量':lambda i:i['shallow'] and i['up'] and not i['dry'],'浅收复':lambda i:i['shallow'] and i['back'],'浅未收复':lambda i:i['shallow'] and not i['back'],'浅且前高至少一小时前':lambda i:i['shallow'] and i['priorGapMin']>=60,'深且前高至少一小时前':lambda i:not i['shallow'] and i['priorGapMin']>=60}
 for name,test in filters.items():
  for delay in [5,10]:
   if delay==5 and name not in ('全部','浅','较深','浅且前高至少一小时前','深且前高至少一小时前'):continue
   q=[i for i in c if test(i)];res=Counter(i['label'+str(delay)] for i in q)
   k='first' if delay==5 else 'late';z=[i for i in q if i[k+'60'] is not None]
   valid=len(q)-res['窗口不足']
   sym=Counter(i['move'+str(delay+1)]for i in q)
   parts.append(dict(symUp=sym['先上'],symDown=sym['先下'],symTie=sym['同分钟'],symNone=sym['均未触发'],symShort=sym['窗口不足'],group=g,rule=name,delay=delay,events=len(q),n=valid,firstUp=res['先上'],firstDown=res['先下'],tie=res['同分钟'],neither=res['均未触发'],short=res['窗口不足'],upPct=100*res['先上']/valid if valid else None,fixedN=len(z),fixedW=wins(z,k+'60'),fixedGross=tot(z,k+'Gross'),fixedNet=tot(z,k+'60'),avg=mean(z,k+'60')))
 for n in 'SPVC':
  z=[i for i in c if i.get(n+'净额') is not None and i.get('S净额') is not None]
  matched.append(dict(group=g,compare=n,n=len(z),base=tot(z,'S净额'),other=tot(z,n+'净额'),baseW=wins(z,'S净额'),otherW=wins(z,n+'净额')))
for k,z in [('账户对照',acc),('价格路径分组',parts),('同信号对照',matched)]:export(k,z)
print('PASS summaries',len(acc),len(parts),len(matched))
