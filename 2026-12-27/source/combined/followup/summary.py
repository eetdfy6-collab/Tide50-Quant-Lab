from pathlib import Path
import statistics as st,json,csv,io,random,sys,os
from collections import defaultdict
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
ac=[];tr=[];di=[]
for p in sorted(Path('out').glob('*.json')):
 z=json.loads(p.read_bytes());ac+=z['accounts'];tr+=z['trades'];di+=z['diag']
def export(f,rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,list(dict.fromkeys(k for i in rows for k in i)))
 w.writeheader()
 for r in rows:w.writerow({k:round(v,8) if type(v)==float else v for k,v in r.items()})
 b=s.getvalue().encode('utf-8-sig');p=Path(f+'.csv')
 if '--check' not in sys.argv:p.write_bytes(b)
 assert p.read_bytes()==b
main=['dev','check'];prior='janfeb march24 april24 may24 june24 july august sept outside hold'.split()
sets={'主样本':main,'2025':['dev'],'2026前22期':['check'],'2024':prior,'自然月':['month'],'12月上半':['recent'],'12月后十天':['last']}
names={'O':'上轮两类回踩确认','D':'同向间隔60分钟','H':'前方高低点过滤','F':'跳过快速直接突破','B':'跳过直接通道突破'}
def tot(z,k='net'):return sum(i[k] for i in z)
def wins(z):return sum(i['net']>0 for i in z)
def iid(i):return i['g'],i['start'],i['s'],i['signal']
rows=[];diffs=[];isolated=[];parts=[]
for g,period in sets.items():
 for c in ['','2']:
  def sel(z,v):return [i for i in z if i['g'] in period and i['n']==v+c]
  a=sel(ac,'O');b=sel(tr,'O');original={iid(i):i for i in b};bd={iid(i):i for i in sel(di,'O')}
  assert len(original)==len(b)
  for v,name in names.items():
   p=sel(ac,v);q=sel(tr,v);dg=sel(di,v);current={iid(i):i for i in q};assert len(current)==len(q)
   assert [i['start'] for i in a]==[i['start'] for i in p]
   ds=[r['eq']-o['eq'] for r,o in zip(p,a)]
   lo=hi=None
   if len(ds)>=20:
    rng=random.Random(20261227);boot=sorted(st.mean(rng.choices(ds,k=len(ds))) for j in range(5000));lo,hi=boot[124],boot[4874]
   missed=[i for i in b if iid(i) not in current];extra=[i for i in q if iid(i) not in original]
   match=sum(i['net']-original[iid(i)]['net'] for i in q if iid(i) in original)
   assert abs(sum(ds)-(tot(extra)-tot(missed)+match))<1e-6
   blocked=[i for i in b if iid(i) in bd and {'H':bd[iid(i)]['crowded'],'D':bd[iid(i)]['repeat'],'B':i['type']=='breakout','F':i['type']=='fast','O':False}[v]]
   row=dict(group=g,n=v+c,name=name,periods=len(ds),eq=st.mean(i['eq'] for i in p),delta=st.mean(ds),median=st.median(i['eq']for i in p),worst=min(i['eq']for i in p),maxDD=max(i['dd']for i in p),minEq=min(i['low']for i in p),trades=len(q),winners=wins(q),winPct=100*wins(q)/len(q) if q else None,avgTrade=tot(q)/len(q) if q else None,profits=wins(p),maxCount=max(i['count'] for i in p),both=sum(i['count']>=40 and i['win']*4>=i['count']*3 for i in p),rebEq=tot(p,'reb')/len(p),rebProfits=sum(i['reb']>100 for i in p),held=100*tot(p,'held')/tot(p,'samples'),gross=tot(q,'gross'),fee=tot(q,'fee'),slip=tot(q,'slip'),fund=tot(q,'fund'),net=tot(q),better=sum(i>1e-7 for i in ds),worse=sum(i< -1e-7 for i in ds),lo=lo,hi=hi,omit=(sum(ds)-max(ds))/(len(ds)-1) if len(ds)>1 else None,noTopPnL=tot(q)-max((i['net'] for i in q),default=0),fixedBlocked=len(blocked),fixedNet=tot(blocked),fixedWin=wins(blocked),blocked=sum(i['blocked']for i in dg),missing=len(missed),missingNet=tot(missed),extra=len(extra),extraNet=tot(extra),matchedDelta=match)
   rows.append(row)
   if g not in ['2025','2026前22期']:
    diffs.extend(dict(**i,base=o['eq'],delta=i['eq']-o['eq']) for i,o in zip(p,a))
    isolated.extend(dict(test=v+c,**i,repeat=bd[iid(i)]['repeat'],crowded=bd[iid(i)]['crowded']) for i in blocked)
   for k in ['fast','breakout','retest','wait','pullback']:
    u=[i for i in q if i['type']==k];parts.append(dict(group=g,n=v+c,kind=k,count=len(u),wins=wins(u),gross=tot(u,'gross'),fee=tot(u,'fee'),slip=tot(u,'slip'),fund=tot(u,'fund'),net=tot(u)))
   if not c or g in ['主样本','自然月','2024']:
    print(g,v+c,*[round(row[k],2) if row[k]!=None else '-' for k in 'eq delta trades winPct maxDD worst rebEq profits both omit lo hi'.split()])
for f,r in [('各方案对照',rows),('逐期余额',diffs),('分支贡献',parts),('原仓被筛明细',isolated),('开仓决策',di),('交易账本',tr)]:export(f,r)
print('PASS',len(rows),'summaries',len(diffs),'periods',len(tr),'trades',len(di),'decisions')
