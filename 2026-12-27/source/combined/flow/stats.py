from pathlib import Path
import csv,sys,io,statistics as st,math,random,collections
root=Path('flow')
def get(x):
 if not x:return None
 if x=='True':return True
 if x=='False':return False
 try:return float(x)
 except ValueError:return x
def load(k):
 with (root/(k+'.csv')).open(encoding='utf-8-sig',newline='') as f:return [{k:get(v) for k,v in r.items()} for r in csv.DictReader(f)]
def export(k,z):
 f=root/(k+'.csv');s=io.StringIO(newline='')
 w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for row in z for k in row)))
 w.writeheader();w.writerows(z);b=s.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:f.write_bytes(b)
 assert f.read_bytes()==b
def group(i):return '主区间' if i['g']=='month' else '新增留出' if i['g']=='early' else i['start'][:4]
def sub(z,g):
 if g in ['2025','2026']:return [i for i in z if i['g']=='month' and i['start'].startswith(g)]
 return [i for i in z if group(i)==g]
def avg(z,k):return st.mean(i[k] for i in z) if z else None
def tot(z,k='net'):return sum(i[k] for i in z)
def wins(z,k='net'):return sum(i[k]>0 for i in z)
def pct(a,b):return 100*a/b if b else None
def boot(v):
 if len(v)<2:return [None,None]
 # Explicitly resample matching independent windows, not individual orders.
 rng=random.Random(23650)
 a=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(5000))
 return a[124],a[4874]
def cost(r):return dict(gross=tot(r,'gross'),slip=tot(r,'slip'),fee=tot(r,'fee'),fund=tot(r,'fund'),net=tot(r),reb65=tot(r)+.65*tot(r,'fee'))
names={'D':'跳过直接突破和二试多','H':'旧策略','E':'第二次试探','J':'仅成交量达标','G':'仅推进达标','C':'成交量和推进都达标','V':'放量且推进效率高','W':'放量但推进效率低','R':'二试加一小时亏损复核','S':'高效率加一小时亏损复核','O':'有逐笔的全部二试','A':'主动买多但推进不足','F':'剔除主动买多却推进不足','B':'主动卖多且价格不跌','T':'主动买多且推进达标','K':'主动买不弱且价格不跌'}
ac=load('逐期余额');en=load('试探逐单');ev=load('候选');logs=load('开仓复核');tr=load('交易账本')
groups=['主区间','2025','2026','2024','2023','新增留出']
res=[];diag=[];cuts=[];mix=[]
for g in groups:
 aa=sub(ac,g);ee=sub(en,g);vv=sub(ev,g);ll=sub(logs,g)
 which=lambda a,n:[i for i in a if i['n']==n]
 for k,name in names.items():
  for suffix in ['','2']:
   n=k+suffix
   rows=sorted(which(aa,n),key=lambda i:i['start'])
   if not rows:continue
   p=which(ee,n);attempt=which(ll,n)
   assert len(p)==sum(i['outcome']=='管理持仓' for i in attempt)
   d=which(aa,'D'+suffix);b={i['start']:i for i in d}
   dif=[i['eq']-b[i['start']]['eq'] for i in rows]
   l,h=boot(dif)
   trades=tot(rows,'count');win=tot(rows,'win')
   v=dict(g=g,n=n,name=name,windows=len(rows),balance=avg(rows,'eq'),vsD=st.mean(dif),ciL=l,ciH=h,better=sum(t>1e-8 for t in dif),worse=sum(t<-1e-8 for t in dif),positive=wins(rows),worst=min(i['eq'] for i in rows),maxDD=max(i['dd'] for i in rows),held=pct(tot(rows,'held'),tot(rows,'samples')),dual=pct(tot(rows,'dual'),tot(rows,'samples')),trades=trades,win=win,winPct=pct(win,trades),totalNet=tot(rows),avgNet=tot(rows)/trades if trades else None,maxCount=max(i['count'] for i in rows),count40=sum(i['count']>=40 for i in rows),win75=sum(i['count']>0 and 4*i['win']>=3*i['count'] for i in rows),balance65=avg(rows,'reb'),signals=len(attempt),busy=sum(i['busy'] for i in attempt),badPrice=sum(i['outcome']=='price' for i in attempt),fills=len(p),green=wins(p),hitRate=pct(wins(p),len(p)),mean=avg(p,'net'),**cost(p),stop=sum(i['why']=='止损' for i in p),goal=sum(i['why']=='主动止盈' for i in p),protect=sum(i['why']=='移动保护' for i in p),expired=sum(i['why']=='持仓超时' for i in p),review=sum(i['why']=='一小时亏损复核' for i in p),grossPositive=wins(p,'gross'),everGreen=sum(i['green'] for i in p),everGoal=sum(i['hit'] for i in p),lostAfterGoal=sum(i['hit'] and i['net']<=0 for i in p),lossGreen=sum(i['green'] and i['net']<=0 for i in p),neverGreen=sum(not i['green'] for i in p),same500=tot(p,'fixed'))
   assert abs(v['gross']-v['fee']-v['slip']+v['fund']-v['net'])<1e-6
   res.append(v)
   if not p:continue
   for span in ['15','60']:
    seq=[i for i in p if i['trigger'+span]]
    cuts.append(dict(g=g,n=n,span=span,fills=len(p),cut=len(seq),lostWinners=wins(seq),prior=tot(p),after=tot(p,'cut'+span),delta=tot(p,'cut'+span)-tot(p)))
   if k in 'RS':
    ref=('E' if k=='R' else 'V')+suffix
    a={i['signal']:i for i in which(ee,ref)}
    b={i['signal']:i for i in p}
    for at in sorted(a.keys()|b.keys()):
     old=a.get(at,{});new=b.get(at,{})
     mix.append(dict(g=g,n=n,ref=ref,signal=at,old=old.get('net'),new=new.get('net'),oldExit=old.get('why'),newExit=new.get('why'),change=new.get('net',0)-old.get('net',0),oldFixed=old.get('fixed'),newFixed=new.get('fixed')))
 for code in 'EJGCVWOAFBTK':
  p=[i for i in vv if code in (i['arms'] if code in 'EJGCVW' else i['micro'] or '')]
  if not p:continue
  q=[i for i in p if i['within'] and i['net60'] is not None]
  diag.append(dict(g=g,n=code,signals=len(p),feasible=len(q),up=sum(i['path']=='先上' for i in q),down=sum(i['path']=='先下' for i in q),untouched=sum(i['path']=='均未触发' for i in q),ambiguous=sum(i['path']=='同分钟' for i in q),wins=wins(q,'net60'),net=tot(q,'net60'),avg=avg(q,'net60'),median=st.median(i['net60'] for i in q) if q else None))
paired=[]
for g in groups:
 for a,b in [('V','D'),('V','E'),('V','C'),('V','W'),('G','D'),('S','V'),('R','E'),('F','O'),('B','D'),('T','D'),('A','D'),('K','B')]:
  for suf in ['','2']:
   idx=lambda n:{i['start']:i['eq'] for i in sub(ac,g) if i['n']==n+suf}
   i,j=idx(a),idx(b)
   if not i or not j:continue
   assert i.keys()==j.keys()
   u=[i[k]-j[k] for k in sorted(i)]
   low,high=boot(u)
   paired.append(dict(g=g,a=a+suf,b=b+suf,diff=st.mean(u),low=low,high=high,positive=sum(x>1e-8 for x in u),negative=sum(x<-1e-8 for x in u),equal=sum(abs(x)<=1e-8 for x in u),drop_best=(sum(u)-max(u))/(len(u)-1),drop_worst=(sum(u)-min(u))/(len(u)-1)))
for k,z in [('账户对照',res),('候选一小时',diag),('早退估算',cuts),('提前离场对照',mix),('同期对照',paired)]:export(k,z)
print('PASS summary',len(res),len(diag),len(paired),len(mix))
