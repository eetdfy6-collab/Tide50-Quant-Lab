from pathlib import Path
import os,sys,json,hashlib,csv,io,statistics as st,random
from collections import defaultdict,Counter
from datetime import datetime
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
preview='--preview' in sys.argv
def save(file,b):
 if preview:return
 p=Path('results')/file;p.parent.mkdir(exist_ok=True)
 if '--check' not in sys.argv:p.write_bytes(b)
 assert p.read_bytes()==b,file
def table(file,rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,list(dict.fromkeys(k for r in rows for k in r)))
 w.writeheader()
 for r in rows:w.writerow({k:round(v,8) if type(v)==float else v for k,v in r.items()})
 save(file+'.csv',s.getvalue().encode('utf-8-sig'))
def read(p):return json.loads(Path(p).read_bytes())
def near(a,b):assert abs(a-b)<1e-7,(a,b)
def key(i):return (i['g'],i['start'],i['s'],i['signal'])
def delta(a,b):return int((datetime.fromisoformat(a)-datetime.fromisoformat(b)).total_seconds()/60)
def net(a,k='net'):return sum(i[k] for i in a)
def wins(a):return sum(i['net']>0 for i in a)
def cat(i):return 'quick' if i.get('origin')=='fast' else i['type']
def asdict(a):
 z={key(i):i for i in a};assert len(z)==len(a);return z
def subset(a,g,n):return [i for i in a if i['g'] in groups[g] and i['n']==n]
names=dict(A='原版',F='跳过快速回踩',Y='二次确认',C='强度和缩量',X='只看强度',V='只看缩量',N='放宽到中点',G='提高直接突破门槛',K='再跳过普通回踩',O='普通回踩也确认')
prior='march24 april24 may24 june24 july august sept outside hold'.split()
groups=dict(main=['dev','check'],y25=['dev'],y26=['check'],prior=prior,dec=['recent','last'],month=['month'])
labels=['main','month']+prior
if not preview:labels+=['janfeb'];groups['new']=['janfeb']
ac=[];tr=[];events=[];features=[];gates=[];refs=rt=0
for label in labels:
 p=read('out/'+label+'.json');q=read('out/extra_'+label+'.json')
 for k,out in [('accounts',ac),('trades',tr),('delayed',events)]:
  assert [i for i in p[k] if i['n'][0]=='Y']==[i for i in q[k] if i['n'][0]=='Y']
  out.extend(p[k]);out.extend(i for i in q[k] if i['n'][0]!='Y')
 features+=p['features'];gates+=p['gates']
 refs+=p['matched'];rt+=p['matchedTrades']
 if label!='janfeb':
  b=read('runs/'+label+'.json')
  for k in ['accounts','trades']:
   filt=lambda z:[r for r in z[k] if r['n'][0] in 'AFY']
   assert filt(p)==filt(b)
ft=asdict(features);gt=asdict(gates)
assert len(set(r['id'] for r in ac))==len(ac)==(91 if preview else 95)*20
by=defaultdict(list);tp=0
for i in tr:by[i['id']].append(i)
for a in ac:
 z=by[a['id']];n=a['n'];v=n[0];m=2 if n.endswith('2') else 1
 assert wins(z)==a['win'] and len(z)==a['count']
 for k in ['net','fee','slip','fund']:near(net(z,k),a[k])
 near(a['eq'],100+a['net']);near(a['reb'],a['eq']+.65*a['fee'])
 last={}
 for r in sorted(z,key=lambda i:i['entry']):
  q=r['q'];d=r['d'];s=r['s'];assert q*d>0
  assert a['start']<r['signal']<r['entry']<r['exit']<=a['end']
  assert last.get(s,a['start'])<=r['entry'];last[s]=r['exit']
  near(r['entryRaw']*(1+d*.0006*m),r['entryPrice'])
  near(r['exitRaw']*(1-d*.0006*m),r['exitPrice'])
  near(.0005*m*abs(q)*(r['entryPrice']+r['exitPrice']),r['fee'])
  near(r['gross']-r['fee']-r['slip']+r['fund'],r['net'])
  near(q*(r['exitPrice']-r['entryPrice'])-r['fee']+r['fund'],r['net'])
  near(r['margin'],abs(q)*r['entryPrice']/100)
  assert r['margin']<=.05*r['eq']+1e-7
  near(r['goal'],max(.8*r['margin'],4))
  if r['why']=='主动止盈':
   assert r['net']>=r['goal']-1e-7;tp+=1
  dt=delta(r['entry'],r['signal'])
  if cat(r)=='quick':
   h=ft[key(r)];assert v!='F'
   fast={'C':h['power'] and h['dry'],'X':h['power'],'V':h['dry'],'A':True}.get(v,False)
   assert dt in ([1,2,3,4] if fast else [6,11,16])
  if cat(r)=='retest':
   assert v!='K'
   if v=='O':assert dt in [6,11,16]
  if v=='G' and cat(r)=='fast':assert gt[key(r)]['advance']>=.5
print('PASS',len(ac),'accounts',len(tr),'trades',tp,'TP floors',len(events),'decisions')
print('PASS',refs,'reference accounts',rt,'reference trades')
for i in features:
 assert delta(i['signal'],i['from']) in [15,30,45,60]
 near(i['impulse'],i['d']*(i['first']-i['edge'])/i['atr0']);near(i['stay'],(i['close']-i['edge'])/(i['first']-i['edge']))
 assert i['power']==(i['impulse']>=.5 and i['stay']>=.5) and i['dry']==(i['volume']<=.5)
for i in events:
 assert delta(i['at'],i['signal']) in (6,11,16)
 if i['reason']=='fill':
  assert i['dir']*(i['close']-i['level'])>0 and i['dir']*(i['px']-i['level'])>0
summary=[];branches=[];paired=[];cost=[];signals=[];why=[];strength=[]
for g in groups:
 for c in ('','2'):
  base=subset(ac,g,'Y'+c)
  y=subset(tr,g,'Y'+c)
  orig=subset(tr,g,'A'+c)
  last={key(i):i for i in subset(events,g,'Y'+c)}
  ay=asdict([i for i in y if cat(i)=='quick'])
  audit=[]
  for i in orig:
   if cat(i)!='quick':continue
   k=key(i);f=ft[k];e=last.get(k,{});reason=e.get('reason','noOffer')
   assert (reason=='fill')==(k in ay)
   audit.append(dict(group=g,cost=c or '1',**f,reason=reason,level=e.get('level'),check=e.get('at'),mark=e.get('px'),confirm=e.get('close'),origTime=i['entry'],origNet=i['net'],origExit=i['exit'],origWhy=i['why'],newTime=ay.get(k,{}).get('entry'),newNet=ay.get(k,{}).get('net')))
  signals+=audit
  for reason in sorted(set(i['reason'] for i in audit)):
   p=[i for i in audit if i['reason']==reason]
   why.append(dict(group=g,cost=c or '1',reason=reason,count=len(p),wins=sum(i['origNet']>0 for i in p),before=net(p,'origNet'),after=sum(i['newNet'] or 0 for i in p),gain=sum(max(0,i['origNet']) for i in p),loss=sum(min(0,i['origNet']) for i in p)))
  for b in ['weak','strong','dryStrong','other']:
   p=[i for i in audit if {'weak':not i['power'],'strong':i['power'],'dryStrong':i['power'] and i['dry'],'other':not(i['power'] and i['dry'])}[b]]
   strength.append(dict(group=g,cost=c or '1',type=b,count=len(p),wins=sum(i['origNet']>0 for i in p),net=net(p,'origNet')))
  for b in ['below0.5','aboveEq0.5']:
   p=[i for i in y if cat(i)=='fast' and (gt[key(i)]['advance']>=.5)==(b=='aboveEq0.5')]
   strength.append(dict(group=g,cost=c or '1',type=b,count=len(p),wins=wins(p),net=net(p)))
  for v,name in names.items():
   n=v+c;a=subset(ac,g,n);z=subset(tr,g,n)
   assert [i['start'] for i in a]==[i['start'] for i in base]
   ds=[i['eq']-j['eq'] for i,j in zip(a,base)]
   lo=hi=None
   if g in ['main','month','prior']:
    rng=random.Random(20261227);boot=sorted(sum(rng.choices(ds,k=len(ds)))/len(ds) for _ in range(5000));lo,hi=boot[124],boot[4874]
   one=dict(group=g,n=n,name=name,periods=len(a),eq=st.mean(i['eq'] for i in a),delta=st.mean(ds),lowCI=lo,highCI=hi,dropBest=(sum(ds)-max(ds))/(len(a)-1),better=sum(d>1e-7 for d in ds),worse=sum(d< -1e-7 for d in ds),median=st.median(i['eq'] for i in a),worst=min(i['eq'] for i in a),maxDD=max(i['dd'] for i in a),minEq=min(i['low'] for i in a),trades=len(z),wins=wins(z),winPct=100*wins(z)/len(z),avgNet=net(z)/len(z),sumNet=net(z),heldPct=100*net(a,'held')/net(a,'samples'),dualPct=100*net(a,'dual')/net(a,'samples'),fee=net(z,'fee'),slip=net(z,'slip'),fund=net(z,'fund'),rebEq=net(a,'reb')/len(a),profitable=sum(i['eq']>100 for i in a),maxCount=max(i['count'] for i in a),count40=sum(i['count']>=40 for i in a),both=sum(i['count']>=40 and i['win']*4>=i['count']*3 for i in a))
   summary.append(one)
   for b in ['quick','retest','fast','breakout','wait','pullback']:
    t=[i for i in z if cat(i)==b];ty=[i for i in y if cat(i)==b]
    branches.append(dict(group=g,n=n,type=b,count=len(t),wins=wins(t),net=net(t),gross=net(t,'gross'),fee=net(t,'fee'),slip=net(t,'slip'),fund=net(t,'fund'),change=net(t)-net(ty)))
   near(sum(i['change'] for i in branches[-6:]),sum(ds))
   if g in ['main','prior','new','month','dec']:
    for i,j in zip(a,base):
     paired.append(dict(**i,base=j['eq'],delta=i['eq']-j['eq']))
   if (g in ['main','new','prior','month'] and v in 'YCKO') or (g=='main' and not c):
    print(g,n,*[round(one[k],3) if one[k]!=None else '-' for k in ['eq','delta','lowCI','highCI','dropBest','better','worse','worst','maxDD','trades','winPct','rebEq','profitable','maxCount']])
for f,rows in [('整户对照',summary),('分支盈亏',branches),('逐期权益',paired),('快速回踩逐笔',signals),('确认去留',why),('强弱分组',strength),('执行决策',events),('全交易记录',tr),('原信号',features),('直接突破',gates)]:
 table(f,rows)
assert not any(r['both'] for r in summary if r['group']=='month')
print('PASS reconciled',len(summary),'comparisons',len(signals),'matched rows')
