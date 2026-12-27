from pathlib import Path
import json,io,sys,os,csv,math,hashlib,random
from statistics import mean,median
from datetime import datetime as dt
from collections import defaultdict,Counter
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise ValueError('需要开启断言')
check='--check' in sys.argv
def save(file,b):
 p=Path('results',file)
 if not check and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,file
def output(name,rows,labels=None):
 w=io.StringIO(newline='');c=csv.writer(w)
 keys=list(labels or dict.fromkeys(k for r in rows for k in r))
 c.writerow(list(labels.values()) if labels else keys)
 for r in rows:c.writerow([round(r[k],9) if type(r.get(k))==float else r.get(k) for k in keys])
 save(name+'.csv',w.getvalue().encode('utf-8-sig'))
def read(p):return json.loads(Path(p).read_bytes())
def near(x,y):assert abs(x-y)<1e-7,(x,y)
def mins(a,b):return round((dt.fromisoformat(a)-dt.fromisoformat(b)).total_seconds()/60)
def amount(z,k='net'):return sum(i[k] for i in z)
def win(z):return sum(i['net']>0 for i in z)
def where(z,**kw):return [i for i in z if all(i.get(k)==v for k,v in kw.items())]
names={'A':'原版','F':'跳过快速转回踩','R':'跳过两类转回踩','Q':'成交量加权守位','U':'时间等权守位','L':'等五分钟守位','Y':'等二次突破','H':'原版止盈后等新线','X':'达标早收','G':'早收后等新线','T':'看完五分钟就早收','M':'动能转弱才早收'}
groups={'main':['dev','check'],'dev':['dev'],'check':['check'],'early':['june24','july','august','sept','outside','hold'],'recent':['recent'],'last':['last'],'month':['month'],'may24':['may24']}
files=['main','month','june24','july','august','sept','outside','hold','may24']
packs=[read('runs/'+f+'.json') for f in files]
def flat(k):return [r for p in packs for r in p[k]]
ac,tr,qual,delays,blocks,cho,mom=map(flat,['accounts','trades','quality','delayed','blocks','choices','mom'])
assert len(ac)==len({r['id'] for r in ac})==87*24
def pick(rows,g,n):return [r for r in rows if r['g'] in groups[g] and r['n']==n]
book=defaultdict(list)
for r in tr:book[r['id']].append(r)
def idof(r):return r['g'],r['start'],r['k']
quality={idof(i):i for i in qual}
assert len(quality)==len(qual)
dec={(i['id'],i['s'],i['entry']):i for i in cho}
waiting={(r['id'],r['s'],r['signal']):r for r in delays if r['reason']=='fill'}
assert len(waiting)==sum(r['reason']=='fill' for r in delays)
assert len(dec)==len(cho)
totalTP=0
for a in ac:
 name=a['n'];v=name[0];z=book[a['id']];m=2 if name.endswith('2') else 1
 assert a['count']==len(z) and a['win']==win(z)
 for k in ('net','fund','fee','slip'):near(amount(z,k),a[k])
 near(100+a['net'],a['eq'])
 near(a['eq']+.65*a['fee'],a['reb'])
 assert mins(a['end'],a['start'])==a['samples']
 assert len({(r['k'],r['type'],r['d']) for r in z})==len(z)
 last={};cool={}
 for r in sorted(z,key=lambda r:r['entry']):
  assert r['entry']>=last.get(r['s'],a['start'])
  last[r['s']]=r['exit']
  assert a['start']<r['signal']<r['entry']<r['exit']<=a['end']
  q=r['q'];d=r['d'];s=r['s'];assert q*d>0
  near(r['entryPrice'],r['entryRaw']*(1+.0006*m*d));near(r['exitPrice'],r['exitRaw']*(1-.0006*m*d))
  near(r['fee'],abs(q)*.0005*m*(r['entryPrice']+r['exitPrice']))
  near(r['net'],r['gross']-r['fee']-r['slip']+r['fund'])
  near(r['net'],q*(r['exitPrice']-r['entryPrice'])-r['fee']+r['fund'])
  near(r['margin'],abs(q)*r['entryPrice']/100)
  near(r['goal'],max(4,.8*r['margin']))
  assert r['margin']<=.05*r['eq']+1e-7
  if r['why'] in ['主动止盈','提前止盈']:
   assert r['net']>=r['goal']-1e-7
   totalTP+=1
  if (s,d) in cool:assert mins(r['signal'],cool[s,d])>=15
  if (v=='H' and r['why']=='主动止盈') or (v=='G' and r['why']=='提前止盈'):cool[s,d]=r['exit']
  if r['why']=='提前止盈':
   c=dec[r['id'],s,r['entry']]
   assert r['type']=='fast' and v in 'XGTM' and c['at']<=r['exit']
   assert v!='M' or c['weak']
  if r['type']=='retest' and r['origin']=='fast':
   info=quality[idof(r)]
   assert info['from']==r['setup'] and v not in 'FR'
   if v in 'QU': assert info['pass'+v]
   if v in 'LY':
    w=waiting[r['id'],s,r['signal']]
    assert w['at']==r['entry'] and mins(r['entry'],r['signal']) in ([6] if v=='L' else [6,11,16])
    assert d*(w['close']-w['level'])>0 and d*(w['px']-w['level'])>0
    assert d*(w['px']-w['close'])<=.5*info['atr']
for i in cho:
 gap=mins(i['at'],i['first'])
 assert (gap==1 if i['n'][0] in 'XG' else 6<=gap<=10)
for r in blocks:
 assert mins(r['signal'],r['stamp'])<15 and r['at']>=r['stamp'] and r['n'][0] in 'HG'
 assert any(i['s']==r['s'] and i['d']==r['dir'] and i['exit']==r['stamp'] and i['why']==('提前止盈' if r['n'][0]=='G' else '主动止盈') for i in book[r['id']])
for r in qual:
 for k,b,x in [('Q','kept','weighted'),('U','clock','flat')]:
  if abs(3*r[b]-2)>1e-10:assert r['pass'+k]==(3*r[b]>=2 and r['d']*(r['close']-r[x])>0)
print('PASS',len(ac),'accounts',len(tr),'ledger rows',totalTP,'TP above floor',amount(packs,'matched'),'matched accounts',amount(packs,'matchedTrades'),'matched trades')
def paired(a,b):
 assert len(a)==len(b) and [i['start'] for i in a]==[i['start'] for i in b]
 delta=[r['eq']-s['eq'] for r,s in zip(a,b)]
 lo=hi=None
 if len(a)>=10:
  rng=random.Random(20261227)
  boot=sorted(sum(rng.choices(delta,k=len(a)))/len(a) for _ in range(5000))
  lo,hi=boot[124],boot[4874]
 return dict(delta=mean(delta),lo=lo,hi=hi,up=sum(x>1e-7 for x in delta),down=sum(x< -1e-7 for x in delta),worstChange=min(r['eq'] for r in a)-min(r['eq'] for r in b))
def summary(rows):
 n=len(rows);cnt=amount(rows,'count');w=amount(rows,'win')
 return dict(periods=n,count=cnt,win=w,wr=w*100/cnt if cnt else None,mean=mean(r['eq'] for r in rows),median=median(r['eq'] for r in rows),net=amount(rows),per=amount(rows)/cnt if cnt else None,
  worst=min(r['eq'] for r in rows),low=min(r['low'] for r in rows),dd=max(r['dd'] for r in rows),reb=mean(r['reb'] for r in rows),profit=sum(r['eq']>100 for r in rows),exposure=100*amount(rows,'held')/amount(rows,'samples'),dual=100*amount(rows,'dual')/amount(rows,'samples'),
  fee=amount(rows,'fee'),slip=amount(rows,'slip'),fund=amount(rows,'fund'),enough=sum(i['count']>=40 for i in rows),good=sum(i['count']>0 and i['win']*4>=i['count']*3 for i in rows),both=sum(i['count']>=40 and i['win']*4>=i['count']*3 for i in rows))
stats=[];compare=[];ranks={}
contrasts=[('Q','F'),('U','F'),('Q','U'),('L','F'),('Y','F'),('Y','L'),('G','X'),('M','T'),('T','X')]
for g in groups:
 for cost in ['','2']:
  order={n:sorted(pick(ac,g,n+cost),key=lambda r:r['start']) for n in names}
  for n,title in names.items():
   row=dict(g=g,n=n+cost,title=title,**summary(order[n]),**paired(order[n],order['A']))
   stats.append(row);ranks[g,n+cost]=row
  for n,b in contrasts:compare.append(dict(g=g,n=n+cost,base=b+cost,**paired(order[n],order[b])))
output('整户对照',stats);output('分段账户',ac);output('规则差额',compare)
output('独立自然月',[dict(i,wr=100*i['win']/i['count'] if i['count'] else None) for i in ac if i['g']=='month'])
output('成交记录',tr,dict(id='账户编号',n='版本',s='合约',d='多1空负1',type='方式',origin='回踩来源',setup='初始信号',signal='策略确认',entry='开仓',exit='平仓',entryPrice='开仓价',exitPrice='平仓价',q='带方向数量',margin='保证金',goal='主动止盈最低净额',why='平仓原因',gross='毛额',fee='手续费',slip='滑点',fund='资金费收付',net='净额'))
pairs=[];detail=[];kept=[];waves=[];decomp=[];history=[]
def subset(z):return [i for i in z if i['type']=='retest' and i.get('origin')=='fast']
def key(r):return (r['start'],r['k'],r['type'],r['d'])
def keyed(z):
 t={key(r):r for r in z}
 assert len(t)==len(z)
 return t
for g in groups:
 for cost in ['','2']:
  curr={n:pick(tr,g,n+cost) for n in names}
  src=subset(curr['A']);base=keyed(src)
  for n in 'AQU LY'.replace(' ',''):
   a=subset(curr[n]);act=keyed(a)
   same=sorted(act.keys()&base.keys())
   sel=where(delays,n=n+cost)
   log=[i for i in sel if i['g'] in groups[g] and i['reason']!='watch']
   diff=[base[k]['d']*(act[k]['entryPrice']/base[k]['entryPrice']-1)*10000 for k in same]
   opportunity=[base[k] for k in sorted(base.keys()-act.keys())]
   kept.append(dict(g=g,n=n+cost,orig=len(src),count=len(a),win=win(a),net=amount(a),gross=amount(a,'gross'),fee=amount(a,'fee'),slip=amount(a,'slip'),fund=amount(a,'fund'),matched=len(same),new=len(a)-len(same),missed=len(opportunity),missWin=win(opportunity),missGains=sum(max(r['net'],0) for r in opportunity),missLoss=sum(min(r['net'],0) for r in opportunity),meanBP=mean(diff) if diff else None,medianBP=median(diff) if diff else None,
    delay=mean(mins(act[k]['entry'],base[k]['entry']) for k in same) if same else None,waited=len(log),lost=len(where(log,reason='lost')),expired=len(where(log,reason='expired')),conflict=len(where(log,reason='conflict')),drift=len(where(log,reason='drift'))))
  if not cost and g in ['dev','check','recent','last','may24']:
   for k,i in base.items():
    j=dict(quality[idof(i)],entry=i['entry'],exit=i['exit'],net=i['net'],why=i['why'])
    for n in 'QULY':
     other=keyed(subset(curr[n])).get(k)
     j[n]=other['net'] if other else None
     j[n+'Entry']=other['entry'] if other else None
     if n in 'LY':
      rec=[l for l in delays if l['id']==i['id'][:-1]+n and l['signal']==i['signal'] and l['s']==i['s']]
      j[n+'Why']=rec[-1]['reason'] if rec else 'unavailable'
      j[n+'BP']=i['d']*(other['entryPrice']/i['entryPrice']-1)*10000 if other else None
    detail.append(j)
  for n,b in [('G','X'),('H','A'),('M','T'),('T','X'),('Y','L'),('M','A')]:
   a=keyed(curr[b]);v=keyed(curr[n])
   blocked=pick(blocks,g,n+cost)
   missed=[a[k] for k in sorted(a.keys()-v.keys())]
   add=[v[k] for k in sorted(v.keys()-a.keys())]
   common=sorted(v.keys()&a.keys())
   effect=sum(v[k]['net']-a[k]['net'] for k in common)
   delta=amount(curr[n])-amount(curr[b])
   near(delta,effect+amount(add)-amount(missed))
   decomp.append(dict(g=g,n=n+cost,base=b+cost,blocks=len(blocked),missing=len(missed),missWin=win(missed),missedNet=amount(missed),add=len(add),extraNet=amount(add),matched=len(common),matchDelta=effect,delta=delta))
   if n in 'HG' and g!='main':
    for l in blocked:
     orig=[i for i in curr[b] if i['s']==l['s'] and i['signal']==l['signal'] and i['start']==l['start'] and i['d']==l['dir']]
     history.append(dict(l,base=b+cost,baseNet=orig[0]['net'] if orig else None,baseEntry=orig[0]['entry'] if orig else None))
  m=pick(mom,g,'A'+cost)
  assert len(m)==len(where(curr['A'],type='fast'))
  for label,rows in [('全体',m),('到1R',[r for r in m if r['first']]),('过早退出',[r for r in m if r['first'] and not r['at5']]),('强',where(m,weak5=False)),('弱',where(m,weak5=True))]:
   waves.append(dict(g=g,n='A'+cost,label=label,count=len(rows),tp=len(where(rows,why='主动止盈')),wins=win(rows),net=amount(rows),early=sum(bool(r['canT']) for r in rows),X=amount(rows,'onX'),T=amount(rows,'onT'),M=amount(rows,'onM'),delta=amount(rows,'onM')-amount(rows)))
  for j in ['passQ','passU']:
   for ok in [True,False]:
    selected=[r for r in src if quality[idof(r)][j]==ok]
    pairs.append(dict(g=g,n=j[-1]+cost,passed=ok,count=len(selected),wins=win(selected),net=amount(selected),gross=amount(selected,'gross')))
output('守位固定原仓',pairs);output('信号明细',detail);output('回踩成交变化',kept)
output('五分钟动能原仓',waves);output('动能逐笔',mom);output('重开拦截逐笔',history)
output('整户差额分解',decomp);output('延迟执行逐笔',delays);output('动能决策记录',cho)
assert len([r for r in detail if r['g'] in ['dev','check']])==102
assert sum(r['both'] for r in stats if r['g']=='month')==0
print('PASS 102 original retests / 0 months meeting both goals')
if __name__=='__main__' and not check:
 for n in names:
  p=lambda g,s='':ranks[g,n+s]
  print(n,*(round(p(g)['mean'],3) for g in ['dev','check','main','early','may24','recent','last','month']),*(round(p(g,'2')['mean'],3) for g in ['dev','check','main','month']),*(round(p('main')[k],3) for k in ['count','wr','dd','worst','exposure','lo','hi']),*(round(p('month')[k],3) for k in ['count','wr','reb','worst','enough','profit']))
 for z in [compare,kept,waves,decomp,pairs]:
  for i in z:
   if i['g']=='main' and len(i['n'])==1:print(*(round(r,4) if type(r)==float else r for r in i.values()))
