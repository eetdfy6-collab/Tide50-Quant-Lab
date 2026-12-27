"""Offline ledger reconciliation. Python 3.11, stdlib only."""
from pathlib import Path
from statistics import mean,median
from datetime import datetime
from collections import Counter,defaultdict
import io,json,csv,sys,random,os,hashlib
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise ValueError('assertions required')
check='--check' in sys.argv
out=Path('results')
if not check:out.mkdir(exist_ok=True)
def emit(name,b):
 p=out/name
 if not check and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,p
def csvout(name,rows,labels=None):
 f=io.StringIO(newline='')
 keys=list(labels or dict.fromkeys(k for row in rows for k in row))
 w=csv.writer(f);w.writerow([labels[k] for k in keys] if labels else keys)
 for r in rows:w.writerow([round(r[k],9) if type(r.get(k))==float else r.get(k) for k in keys])
 emit(name+'.csv',f.getvalue().encode('utf-8-sig'))
def read(path):return json.loads(Path(path).read_bytes())
def near(a,b):
 assert abs(a-b)<1e-7,(a,b)
def tot(r,k='net'):return sum(i[k] for i in r)
def minutes(a,b):return int((datetime.fromisoformat(a)-datetime.fromisoformat(b)).total_seconds()/60)
def wins(x):return sum(i['net']>0 for i in x)
def tp(x):return sum(i['why']=='主动止盈' for i in x)
def fmt(x):return round(x,4)
def cut(r,**kw):return [i for i in r if all(i[k]==v for k,v in kw.items())]
files=['main','month','june24','july','august','sept','outside','hold']
packs=[read('runs/'+prefix+f+'.json') for prefix in ['','v-','p-'] for f in files]
ac=[i for p in packs for i in p['accounts']]
tr=[i for p in packs for i in p['trades']]
hist=[i for p in packs[8:16] for i in p.get('history',[])]
book=defaultdict(list)
for r in tr:book[r['id']].append(r)
assert len(set(a['id'] for a in ac))==len(ac)==84*18
active=0
for a in ac:
 z=book[a['id']];m=2 if a['n'].endswith('2') else 1
 assert len(z)==a['count'] and wins(z)==a['win']
 assert len({(r['k'],r['type']) for r in z})==len(z)
 near(tot(z),a['net']);near(100+a['net'],a['eq'])
 near(a['fastNet'],tot(cut(z,type='fast')))
 for k in ['fund','fee','slip']:near(tot(z,k),a[k])
 near(a['eq']+.65*a['fee'],a['reb'])
 last={}
 for r in sorted(z,key=lambda x:x['entry']):
  assert a['start']<r['signal']<r['entry']<r['exit']<=a['end']
  assert r['entry']>=last.get(r['s'],a['start'])
  last[r['s']]=r['exit']
  q=r['q'];d=r['d'];assert d*q>0
  near(r['entryPrice'],r['entryRaw']*(1+.0006*m*d));near(r['exitPrice'],r['exitRaw']*(1-.0006*m*d))
  near(r['fee'],abs(q)*.0005*m*(r['entryPrice']+r['exitPrice']))
  near(r['net'],r['gross']-r['fee']-r['slip']+r['fund'])
  near(r['net'],q*(r['exitPrice']-r['entryPrice'])-r['fee']+r['fund'])
  near(r['margin'],abs(q)*r['entryPrice']/100)
  near(r['goal'],max(4,.8*r['margin']))
  assert r['margin']<=.05*r['eq']+1e-7
  if r['why'] in ['主动止盈','提前止盈']:
   assert r['net']>=r['goal']-1e-7
   active+=1
  if r['why']=='提前止盈':assert a['n'][0] in 'XSVP' and r['type']=='fast'
assert len(hist)==sum(r['why']=='提前止盈' and r['n'][0]=='V' for r in tr)
for a in [a for a in ac if a['n'][0]=='V']:
 key=lambda i:(i['k'],i['entry'],i['d'],i['type'])
 assert sorted(map(key,book[a['id']]))==sorted(map(key,book[a['id'].replace('_V','_A')]))
hP=[i for p in packs[16:] for i in p.get('history',[])]
assert len(hP)==sum(r['why']=='提前止盈' and r['n'][0]=='P' for r in tr)
for h in hP:
 z=cut(book[h['id']],s=h['s'])
 item,=cut(z,entry=h['entry'])
 assert item['exit']==h['took']<h['released'] and item['why']=='提前止盈'
 assert not any(h['took']<=i['entry']<h['released'] and i['type']=='breakout' and i['d']==item['d'] for i in z)
mismatch=[]
for h in hist:
 assert h['entry']<h['took']<h['released']<=h['end']
 z=cut(book[h['id']],s=h['s'])
 assert not any(h['took']<=i['entry']<h['released'] for i in z)
 match=cut(book[h['id'].replace('_V','_A')],s=h['s'],entry=h['entry'])
 assert len(match)==1
 h['origExit']=match[0]['exit']
 if h['released']!=h['origExit']:mismatch.append(h)
assert len(mismatch)==1 and mismatch[0]['n']=='V2' and mismatch[0]['g']=='month'
print('PASS',len(ac),'accounts',len(tr),'trades',active,'active TP',len(hist),'shadow exits')
print('PASS',tot(packs,'matched'),'reference accounts',tot(packs,'matchedTrades'),'reference fills')
names=dict(A='原版',X='达标早收',S='仅弱单早收',D='弱单保护到半R',J='空仓按分钟保护',B='看历史振幅',K='看前高前低',V='早收后原仓结束再开同币',P='早收仅拦同向普通突破')
groups={'dev':['dev'],'check':['check'],'main':['dev','check'],'june24':['june24'],'second24':['july','august','sept','outside','hold'],'recent':['recent'],'month':['month']}
def subset(seq,g,n):return [r for r in seq if r['g'] in groups[g] and r['n']==n]
def ci(d):
 if len(d)<10:return [None,None]
 rng=random.Random(20261227)
 v=sorted(sum(rng.choices(d,k=len(d)))/len(d) for _ in range(5000))
 return v[124],v[4874]
summary=[]
for g in groups:
 for cost in ('','2'):
  base=sorted(subset(ac,g,'A'+cost),key=lambda i:i['start'])
  for method,title in names.items():
   n=method+cost
   a=sorted(subset(ac,g,n),key=lambda i:i['start'])
   assert [(i['start'],i['end']) for i in a]==[(i['start'],i['end']) for i in base]
   d=[i['eq']-j['eq'] for i,j in zip(a,base)]
   lo,hi=ci(d);equity=[r['eq'] for r in a]
   cnt=tot(a,'count');w=tot(a,'win')
   summary.append(dict(g=g,n=n,title=title,periods=len(a),trades=cnt,wins=w,wr=100*w/cnt if cnt else None,net=tot(a),avg=tot(a)/cnt if cnt else None,
    mean=mean(equity),median=median(equity),worst=min(equity),worstDelta=min(equity)-min(i['eq'] for i in base),dd=max(i['dd'] for i in a),floor=min(i['low'] for i in a),
    delta=mean(d),ci025=lo,ci975=hi,better=sum(x>1e-7 for x in d),worse=sum(x<-1e-7 for x in d),
    fast=tot(a,'fast'),fastNet=tot(a,'fastNet'),earlier=tot(a,'earlier'),fee=tot(a,'fee'),slip=tot(a,'slip'),fund=tot(a,'fund'),reb=mean(i['reb'] for i in a),
    exposure=100*tot(a,'held')/tot(a,'samples'),dual=100*tot(a,'dual')/tot(a,'samples'),profitable=sum(i['eq']>100 for i in a),
    enough=sum(i['count']>=40 for i in a),good=sum(i['count']>0 and 4*i['win']>=3*i['count'] for i in a),both=sum(i['count']>=40 and 4*i['win']>=3*i['count'] for i in a)))
def summaryrow(g,n):return cut(summary,g=g,n=n)[0]
passes=[v for v in names if v!='A' and all(r['delta']>1e-7 and r['worstDelta']>=-1e-7 for r in summary if r['g'] in ['dev','check'] and r['n'][0]==v)]
assert not passes
assert not any(r['both'] for r in cut(summary,g='month'))
fast=sorted(cut(subset(tr,'main','A'),type='fast'),key=lambda r:r['entry'])
prior={r['k']:r for r in read('ref/early.json')}
assert len(fast)==145==len(prior)
for r in fast:
 assert r['first']==prior[r['k']]['one']
 if r['first']:
  assert r['stay']>=5 and (r['speed']>60 or r['peerBP']<=0)==r['weak']
  r['nextOK']=r['nextNet']>=r['goal']
 if r['earlier']:
  assert r['first']<r['earlier']<r['exit'] and r['early']>=r['goal']
bands=[]
for g in ('dev','check','june24','second24','recent'):
 z=cut(subset(tr,g,'A'),type='fast')
 reach=[r for r in z if r['first']]
 for kind,sel in [('全体',z),('未到1R',[r for r in z if not r['first']]),('到1R',reach),('到1R但未主动止盈',[r for r in reach if r['why']!='主动止盈']),('主动止盈',cut(reach,why='主动止盈')),('强',cut(reach,weak=False)),('弱',cut(reach,weak=True)),('快',[r for r in reach if r['speed']<=60]),('慢',[r for r in reach if r['speed']>60]),('另一币同向',[r for r in reach if r['peerBP']>0]),('另一币未同向',[r for r in reach if r['peerBP']<=0]),('有空间',cut(z,room=True)),('空间小',cut(z,room=False)),('无阻挡',cut(z,clear=True)),('有阻挡',cut(z,clear=False)),('缺少极值',cut(z,clear=None))]:
  bands.append(dict(g=g,kind=kind,count=len(sel),wins=wins(sel),tp=tp(sel),net=tot(sel),first=sum(bool(i['first']) for i in sel),now=sum(i['goalNow'] for i in sel),next=sum(i.get('nextNet',-1e6)>=i['goal'] for i in sel),both=sum(i['goalNow'] and i.get('nextNet',-1e6)>=i['goal'] for i in sel),earlyN=sum(bool(i['earlier']) for i in sel),Xdelta=tot(sel,'earlyDelta'),Sdelta=tot(sel,'weakDelta'),save=sum(max(0,i['earlyDelta']) for i in sel),lost=sum(min(0,i['earlyDelta']) for i in sel),gross=tot(sel,'gross'),fee=tot(sel,'fee'),slip=tot(sel,'slip'),fund=tot(sel,'fund')))
detail=[];diffs=[];pooled=[]
def keyed(z):return {(r['start'],r['k'],r['type'],r['d']):r for r in z}
for g in ['dev','check','june24','second24','recent','month']:
 for c in ('','2'):
  a=keyed(subset(tr,g,'A'+c))
  for nm in ('X','S','V','P'):
   b=keyed(subset(tr,g,nm+c))
   extra=[b[k] for k in sorted(b.keys()-a.keys())]
   missing=[a[k] for k in sorted(a.keys()-b.keys())]
   same=sorted(a.keys()&b.keys())
   overlap=sum(b[k]['net']-a[k]['net'] for k in same)
   delta=tot(list(b.values()))-tot(list(a.values()))
   near(delta,overlap+tot(extra)-tot(missing))
   diff=dict(g=g,n=nm+c,matched=len(same),commonDelta=overlap,matchedFastDelta=sum(b[k]['net']-a[k]['net'] for k in same if k[2]=='fast'),added=len(extra),addedWin=wins(extra),addedNet=tot(extra),missing=len(missing),missingNet=tot(missing),delta=delta)
   diffs.append(diff)
   if nm!='X':continue
   for kind in ('fast','breakout','all'):
    sub=extra if kind=='all' else cut(extra,type=kind)
    pooled.append(dict(g=g,n='X'+c,kind=kind,count=len(sub),wins=wins(sub),gross=tot(sub,'gross'),fee=tot(sub,'fee'),slip=tot(sub,'slip'),fund=tot(sub,'fund'),net=tot(sub)))
   for x in extra:
    prev=[r for r in a.values() if r['s']==x['s'] and r['entry']<=x['entry']<r['exit']]
    old=prev[0] if prev else {}
    closed=b.get((old.get('start'),old.get('k'),old.get('type'),old.get('d')),{})
    item=dict(x,oldEntry=old.get('entry'),oldExit=old.get('exit'),oldNet=old.get('net'),sameSide=old.get('d')==x['d'],took=closed.get('exit'),priorNet=closed.get('net'),delay=minutes(x['entry'],closed['exit']) if closed else None)
    if not c and g in ['dev','check']:assert old and item['sameSide'] and item['delay']>=0 and closed['why']=='提前止盈'
    detail.append(item)
assert len(cut(detail,g='check',n='X'))==18
assert round(tot(cut(detail,g='check',n='X')),2)==-66.85
assert [len(cut(fast,g=g)) for g in ['dev','check']]==[67,78]
assert sum(bool(r['first']) for r in fast)==68
assert [sum(bool(r['earlier']) for r in cut(fast,g=g)) for g in ['dev','check']]==[28,32]
rows=[dict(a,target40=a['count']>=40,target75=a['count']>0 and a['win']*4>=3*a['count'],wr=100*a['win']/a['count'] if a['count'] else None) for a in ac]
csvout('整户比较',summary)
csvout('分段账户',rows)
csvout('独立自然月',cut(rows,g='month'))
csvout('固定原仓分组',bands)
csvout('收益变化拆分',diffs)
csvout('新增信号分组',pooled)
csvout('V副本释放',hist)
basic=dict(g='时段',s='合约',d='多1空负1',type='开仓类型',signal='信号时间',entry='开仓',exit='平仓',entryPrice='开仓价',exitPrice='平仓价',q='带方向数量',margin='初始保证金',goal='主动止盈最少净额',why='平仓原因',gross='毛额',fee='手续费',slip='模拟滑点',fund='资金费收付',net='净额')
csvout('145笔原仓对照',fast,dict(basic,risk='1R比例',edge='突破边界',ratio='量比',atrPct='ATR百分数',advance='越界ATR倍数',capacity='波动空间比',room='B通过',barrier='最近极值位置比',clear='K通过',first='首次1R',speed='耗时分钟',peerBP='另一币顺向基点',weak='弱单',firstNet='首次1R估计净额',goalNow='当分钟达标',nextNet='下一分钟估计净额',nextOK='下分钟达标',earlier='最早提前兑现',early='X固定数量净额',earlyDelta='X相对原单差额',weakDelta='S相对原单差额',peakR='持有期间顺向最大R'))
more=dict(basic,n='版本',oldEntry='A原开仓',oldExit='A原平仓',oldNet='A原净额',sameSide='同向',took='X前仓退出',priorNet='X前仓净额',delay='相隔分钟')
csvout('X新增明细',detail,more)
csvout('2026新增18笔',cut(detail,g='check',n='X'),more)
csvout('主样本全部成交',[r for r in tr if r['g'] in ['dev','check']],dict(id='账户编号',n='版本',**basic))
print('PASS 145 fast / 68 reached 1R / 60 earlier / 18 extra in 2026')
print('PASS 0 upgrades / 0 months meeting both targets')
if not check:
 for g in ['dev','check','main','month','june24','second24','recent']:
  print(g)
  for n in names:
   r=summaryrow(g,n);s=summaryrow(g,n+'2')
   if g in ['june24','second24','recent'] and n not in 'AXVP':continue
   print(n,*[round(r[k],3) if r[k]!=None else '-' for k in 'trades wins wr avg mean median worst dd delta ci025 ci975 fast fastNet earlier reb exposure enough good profitable'.split()],*(round(s[k],3) for k in ['mean','delta','worstDelta']))
 for i in bands:
  if i['g'] in ['dev','check']:print(*(round(v,3) if type(v)==float else v for v in list(i.values())[:-4]))
 for i in diffs:
  if i['g'] in ['dev','check','second24'] and i['n'] in ['X','V','P']:print(*(round(v,4) if type(v)==float else v for v in i.values()))
path=read('runs/path.json')
assert len(path)==145 and {r['k'] for r in path}=={r['k'] for r in fast}
for g in ([] if check else ['dev','check','main']):
 w=subset(tr,g,'A')
 z=[r for r in path if r['g'] in groups[g]]
 missed=[r for r in z if not r['first']]
 print(g,Counter(r['why'] for r in missed),'half',sum(bool(r['half']) for r in missed), 'peak median',median(r['peakR'] for r in missed),'first hour lost', sum(r['back']!=None and minutes(r['back'],r['entry'])<=60 for r in missed),'had',sum(r['back']!=None and minutes(r['back'],r['entry'])<=60 for r in z if r['first']))
 sl=[r for r in missed if r['sequence']]
 print('stopped',len(sl),Counter(r['sequence'] for r in sl),sum(bool(r['late1']) for r in sl),sum(bool(r['late2']) for r in sl),sum(bool(r['adverse2']) for r in sl),sum(bool(r['late2']) and (not r['adverse2'] or r['late2']<r['adverse2']) for r in sl))
 print('trail',Counter((r['d'],('na' if not r['trail'] else 'same' if r['first']==r['trail'] else 'later' if r['first']<r['trail'] else 'before')) for r in z if r['first']))
 print('under.5',len([r for r in missed if not r['half']]),tot([r for r in missed if not r['half']]),'median minutes to sl',median(minutes(r['exit'],r['entry']) for r in sl))
csvout('145笔价格路径',path)
