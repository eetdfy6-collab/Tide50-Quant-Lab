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
names={'H':'原过滤','D':'去掉直接多','I':'前轮较深且至少120分钟','E':'第二试','P':'第二试且至少120分钟','T':'第三试','S':'三试收窄','F':'三试未收窄','A':'三试且至少120分钟','B':'三试收窄且至少120分钟','Y':'三试收窄且不足120分钟'}
names.update(Z='首试已满两小时',K='首试后才满两小时',Q='第四试',U='四试连续收窄',W='四试未连续收窄')
def tot(z,k='net'):return sum(i[k]for i in z)
def wins(z,k='net'):return sum(i[k]>0 for i in z)
def mean(z,k):return st.mean(i[k] for i in z) if z else None
def group(i):return 'year24' if i['start'].startswith('2024') else i['g']
def sub(z,g):return [i for i in z if group(i)==g]
ac,tr,ev,att=map(read,('逐期余额','交易账本','全部试探','开仓复核'))
acc=[];parts=[];matched=[]
for g in ['month','dev','check','year24','hold23','holdOct','holdNew','holdMay','recent','last']:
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
   r=dict(tp=sum(i['why']=='主动止盈' for i in y),sl=sum(i['why']=='止损' for i in y),group=g,n=n+suffix,name=names[n],windows=len(p),balance=mean(p,'eq'),vsD=st.mean(ds),lowD=lo,highD=hi,better=sum(x>1e-7 for x in ds),worse=sum(x< -1e-7 for x in ds),median=st.median(i['eq'] for i in p),worst=min(i['eq'] for i in p),dd=max(i['dd'] for i in p),heldPct=100*tot(p,'held')/tot(p,'samples'),positive=wins(p),count=len(q),wins=wins(q),winPct=100*wins(q)/len(q) if q else None,maxCount=max(i['count']for i in p),hit40=sum(i['count']>=40 for i in p),hit75=sum(i['count'] and i['win']*4>=3*i['count']for i in p),net=tot(q),avg=mean(q,'net'),reb65=mean(p,'reb'),reb60=mean(p,'eq')+.6*mean(p,'fee'),omit=(tot(p,'eq')-max(i['eq']for i in p))/(len(p)-1) if len(p)>1 else None,signals=len(logs) if n not in 'HDJ' else None,busy=sum(i['busy'] for i in logs),priceFail=sum(not i['busy'] and i['outcome']!='管理持仓' for i in logs),fills=len(y),green=wins(y),gross=tot(y,'gross'),fee=tot(y,'fee'),slip=tot(y,'slip'),fund=tot(y,'fund'),added=tot(y),addedAvg=mean(y,'net'),added65=tot(y)+.65*tot(y,'fee'),dropBest=tot(y)-max((i['net']for i in y),default=0))
   r.update(addedWinPct=100*wins(y)/len(y) if y else None,added60=tot(y)+.6*tot(y,'fee'),dropWorst=tot(y)-min((i['net']for i in y),default=0),fixedSize=tot(y,'fixed'),netOther=tot(q)-tot(y)-tot(base))
   if logs:assert len(y)+r['busy']+r['priceFail']==len(logs)
   acc.append(r)
   if g=='month' and not suffix:print(n,*[round(r[k],2)for k in 'balance vsD fills green added dd'.split()])
 def summary(name,x):
  m=Counter(i['move'] for i in x)
  y=[i for i in x if i['net60'] is not None]
  parts.append(dict(group=g,rule=name,n=len(x),green=m['先上'],red=m['先下'],both=m['同分钟'],neither=m['均未触发'],short=m['窗口不足'],eligible=sum(i['active'] for i in x),inBand=sum(i['within']for i in x),complete=len(y),win60=wins(y,'net60'),gross=tot(y,'gross60'),net=tot(y,'net60'),mean=mean(y,'net60'),median=st.median(i['net60']for i in y) if y else None))
 for n in 'EPTSFABYZKQUW':
  summary(n,[i for i in c if n in (i['arms'] or '')])
 for n in [1,2,3,4]:
  summary('第'+str(n)+'次全部',[i for i in c if i['count']==n])
 for old in [False,True]:
  for narrow in [False,True]:
   summary(('老' if old else '新')+('收窄' if narrow else '未收窄'),[i for i in c if i['active'] and i['count']==3 and i['narrow']==narrow and (i['age']>=120)==old])
 summary('形成时已老',[i for i in c if i['ageFirst']>=120 and i['count']==3 and i['active'] and i['narrow']])
 summary('过程中变老',[i for i in c if i['ageFirst']<120<=i['age'] and i['count']==3 and i['active'] and i['narrow']])
 seq={(i['start'],i['first'],i['count']):i for i in c}
 for i in c:
  if i['count']!=3 or not i['active']:continue
  j=seq[i['start'],i['first'],2]
  if not j['active']:continue
  matched.append(dict(group=g,first=i['first'],second=j['at'],third=i['at'],gap=i['sinceFirst']-j['sinceFirst'],narrow=i['narrow'],age=i['age'],netAt2=j['net60'],netAt3=i['net60'],actual2=j.get('E净额'),actual3=i.get('T净额')))
for k,z in [('账户对照',acc),('路径分组',parts),('同轮比较',matched)]:export(k,z)
lookup={(i['g'],i['start'],i['at']):i for i in ev}
details=[]
for i in tr:
 if i['type']!='tap' or i['n'][0]=='I':continue
 p=lookup[i['g'],i['start'],i['setup']]
 details.append(dict(**i,**{k:p[k] for k in 'first formed age ageFirst sinceFirst edge atr depth prior previousDepth lastGap narrow compression move net60'.split()}))
export('试探分支全部成交',details)
b=[i for i in details if i['g']=='month' and i['n']=='B']
if b:export('主假设自然月逐单',b)
print('PASS summaries',len(acc),len(parts),len(matched),len(details))
z=[i for i in details if i['g']=='month' and i['n']=='U']
if z:export('连续收窄自然月逐单',z)
