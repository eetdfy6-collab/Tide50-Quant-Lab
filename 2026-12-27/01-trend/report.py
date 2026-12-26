from pathlib import Path
from collections import defaultdict,Counter
import csv,json,statistics as st
from itertools import groupby
from datetime import datetime,timedelta,timezone
import sys,math
root=Path(__file__).resolve().parent
out=root/'out'
dest=root/'results'
dest.mkdir(exist_ok=True)
def near(a,b):
    assert abs(a-b)<1e-6,(a,b)
def rows(f):
    return json.loads(f.read_bytes())
def csvout(name,items):
    assert items
    keys=list(dict.fromkeys(k for z in items for k in z))
    def clean(v):
        if isinstance(v,float):return round(v,9)
        return v
    with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(keys)
        w.writerows([[clean(r.get(k)) for k in keys] for r in items])
    with (dest/(name+'.csv')).open(encoding='utf-8-sig',newline='') as fp:
        rd=list(csv.reader(fp));assert len(rd)==len(items)+1 and rd[0]==keys
def cn(t):
    return datetime.fromtimestamp(t/1000,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def num(a,k='net'):return sum(z[k] for z in a)
def rate(a):return sum(z['net']>0 for z in a)*100/len(a) if a else None
def slim(x):
    if isinstance(x,list):return [slim(z) for z in x]
    if isinstance(x,dict):return {k:slim(v) for k,v in x.items()}
    return round(x,7) if isinstance(x,float) else x
files=['primary','primary-lat','hold','hold-lat','outside','outside-lat']
models=['EB','C','P','K','PK','S','L','I','W','X']
rules=dict(zip(models,['上轮原版','收盘后决定','按费用移保护','入场守线','守线与新保护','两根失效退出','多等一分钟','延迟后限价','挂单按时失效','到期与方向复查']))
periods={'check':'2026 年 1–11 月','dev':'2025 全年','outside':'新增历史 · 2024 年 10–11 月','hold':'2024 年 12 月','recent':'2026 年 12 月至 26 日','all':'2025 年至 2026 年 12 月 26 日','new':'末尾 46 小时 45 分'}
cases={'base':'标准成本','double':'双倍成本','stress':'综合压力','stop':'止损滑点翻倍','strict':'挂单穿价 5 基点','lag':'额外延后一分钟','fixed':'成本翻倍但按标准费滑设保护'}
A={}; O=defaultdict(list); days={}; rolling=[];veto=[]
for name in files:
    def get(s): return rows(out/(name+'-'+s+'.json'))
    for a in get('stats'):
        k=a['id'];assert k not in A;A[k]=a
    for z in get('orders'):O[z['id']].append(z)
    for k,v in get('days').items():
        arr=[100]
        for date,amount in sorted(v.items()):arr.append(arr[-1]+amount)
        near(arr[-1],A[k]['balance']);days[k]=arr
    for z in get('rolling'):rolling.append(dict(section=name.split('-')[0],**z))
    veto.extend(get('vetoes'))
for k,a in A.items():
    v=O[k];assert len(v)==a['count']
    if a['n']=='L' and a['m']=='base' and a['g']!='new':
        b=O[a['g']+'_C_lag']
        assert [{j:i for j,i in z.items() if j not in ('id','n','m')} for z in b]==[{j:i for j,i in z.items() if j not in ('id','n','m')} for z in v]
    if a['n'] in ('I','L') and a['g'] not in ('outside',):
        historic=[z for z in rows(root/'ref'/'latency1'/(('hold' if a['g']=='hold' else 'primary')+'-lat-stats.json')) if z['id']==k]
        assert historic==[a]
    a['nonTP']=a['count']-a['tp']
    a['fee65net']=a['net']+.65*a['fee']
    a['timeMeanMin']=st.mean(z['held'] for z in v) if v else None
    a['dropFromInitial']=100-a['low']
    a['SLshare']=100*a['slNet']/a['lossNet'] if a['lossNet'] else None
csvout('账户对照',list(A.values()))
orders=[z for k in A for z in O[k]]
csvout('逐笔明细',orders);csvout('撤单尝试',veto);csvout('30日重启',rolling)
windows=[]
for group in ['primary','hold','outside']:
 for m in ['base','double']:
  for n in models:
    v=[z for z in rolling if z['section']==group and z['m']==m and z['n']==n]
    if v:windows.append(dict(section=group,m=m,n=n,cases=len(v),positive=sum(z['net']>0 for z in v),negative=sum(z['net']<0 for z in v),flat=sum(z['net']==0 for z in v),median=st.median(z['net'] for z in v),worst=min(z['net'] for z in v),minEq=min(z['low'] for z in v),worstDD=max(z['dd'] for z in v),maxN=max(z['count'] for z in v),passBoth=sum(z['count']>=40 and z['wr']>=75 for z in v)))
csvout('30日摘要',windows)
monthly=[]
for g,months in [('outside',['2024-10','2024-11']),('hold',['2024-12']),('all',[f'{y}-{i:02d}' for y in (2025,2026) for i in range(1,13)])]:
 for n in models:
  for m in ('base','double'):
   k=f'{g}_{n}_{m}';assert k in A
   for month in months:
    v=[z for z in O[k] if z['opened'].startswith(month)]
    monthly.append(dict(id=k,month=month,full=int(month!='2026-12'),count=len(v),w=sum(z['net']>0 for z in v),wr=rate(v),net=num(v),tp=sum(z['reason']=='TP' for z in v),met=sum(z['net']>=z['goal'] for z in v),passBoth=int(len(v)>=40 and rate(v)>=75)))
csvout('开仓月份',monthly)
paired=[]; attribution=[]
for g in periods:
 for m in ['base','double','stress']:
  for n1,n2 in [('EB','C'),('C','P'),('C','K'),('C','S'),('C','L'),('L','I'),('L','W'),('W','X'),('L','X')]:
   a,b=[f'{g}_{n}_{m}' for n in [n1,n2]]
   if a not in A or b not in A:continue
   left,right=[{z['key']:z for z in O[k]} for k in [a,b]]
   pairs=[]
   for key in sorted(left.keys()|right.keys()):
    p=left.get(key);q=right.get(key);item=p or q
    netL=p['net'] if p else 0;netR=q['net'] if q else 0
    rec=dict(g=g,m=m,before=n1,after=n2,key=key,signal=cn(item['signal']),side=item['d'],symbol=item['s'],maker=item['maker'],group='both' if p and q else 'gone' if p else 'new',timeL=p and p['opened'],timeR=q and q['opened'],wayL=p and p['reason'],wayR=q and q['reason'],netL=netL,netR=netR,delta=netR-netL,fixedL=p['netBP']*.05 if p else 0,fixedR=q['netBP']*.05 if q else 0)
    if p and q:
        assert p['d']==q['d'] and p['s']==q['s']
        size=p['q']/q['q']
        rec.update(entryDelta=p['q']*(p['rawIn']-q['rawIn']),exitDelta=p['q']*(q['rawOut']-p['rawOut']),feeDelta=p['fee']-q['fee']*size,slipDelta=p['slip']-q['slip']*size,fundDelta=q['fund']*size-p['fund'],sizeDelta=q['net']*(1-size))
        near(sum(rec[k] for k in ['entryDelta','exitDelta','feeDelta','slipDelta','fundDelta','sizeDelta']),netR-netL)
    paired.append(rec);pairs.append(rec)
   near(num(pairs,'delta'),A[b]['net']-A[a]['net'])
   for key in ('gone','new','both'):
    v=[r for r in pairs if r['group']==key]
    attribution.append(dict(g=g,m=m,before=n1,after=n2,group=key,count=len(v),maker=num(v,'maker'),winsL=sum(r['netL']>0 for r in v),winsR=sum(r['netR']>0 for r in v),**{field:num(v,field) for field in ['netL','netR','delta','fixedL','fixedR']},**{f:num(v,f) if key=='both' else None for f in ['entryDelta','exitDelta','feeDelta','slipDelta','fundDelta','sizeDelta']}))
csvout('按信号配对',paired);csvout('差额分解',attribution)
losses=[];parts=[]
exitnames={'SL':'初始止损','TP':'主动止盈','MOVE':'移动保护','TIME':'持满十二小时','TURN':'方向反转','FAIL':'两根失效','END':'期末结算'}
for g in ['all','hold','outside','check','dev','recent']:
 v=O[g+'_C_base']
 comp={n:{z['key']:z for z in O[g+'_'+n+'_base']} for n in ('P','K','S','L','X')}
 for z in v:
    if z['net']>=0:continue
    tags=[exitnames[z['reason']]]
    tags+=['已记录的持仓分钟开盘无顺向浮动' if not z['maxFavBP'] else '有过顺向浮动']
    if z['overlap']:tags.append('与另一币同向重叠开仓')
    if z['gross']>0:tags.append('毛盈利被成本抵消')
    row=dict(g=g,币种=z['s'],开仓=z['opened'],平仓=z['closed'],方向='多' if z['d']==1 else '空',类型=z['type'],退出=exitnames[z['reason']],说明='，'.join(tags),开仓前权益=z['eq'],模拟保证金=z['margin'],净亏=z['net'],权益损益百分比=z['net']*100/z['eq'],亏损相对保证金倍数=-z['net']/z['margin'],毛额=z['gross'],手续费=z['fee'],滑点=z['slip'],资金净额=z['fund'],最有利分钟开盘基点=z['maxFavBP'],最不利分钟开盘基点=z['maxBadBP'],采样分钟数=z['act'],失守分钟数=z['under'],持有分钟=z['held'],key=z['key'])
    for n,alt in comp.items():
        row[n+'退出']=alt[z['key']]['reason'] if z['key'] in alt else '未开'
        row[n+'净基点']=alt[z['key']]['netBP'] if z['key'] in alt else None
    losses.append(row)
 for field in ['s','d','type','reason','regime','maker','overlap']:
    for value in sorted(set(z[field] for z in v)):
        w=[z for z in v if z[field]==value]
        parts.append(dict(g=g,field=field,value=value,count=len(w),w=sum(z['net']>0 for z in w),wr=rate(w),net=num(w),fixed500=num(w,'netBP')*.05,medianBP=st.median(z['netBP'] for z in w),lossNet=num([z for z in w if z['net']<0]),sl=sum(z['reason']=='SL' for z in w),tp=sum(z['reason']=='TP' for z in w)))
csvout('原策略每笔亏损',losses);csvout('分组表现',parts)
flags=[]
for g in ['dev','check','outside','hold','recent','all']:
 for m in ['base','double']:
    c,p=[A[f'{g}_{n}_{m}'] for n in ['C','P']]
    flags.append(dict(g=g,m=m,netDelta=p['net']-c['net'],drawdownDelta=p['dd']-c['dd'],lostMovesC=c['move']-c['mw'],lostMovesP=p['move']-p['mw'],netPass=int(p['net']>=c['net']-1e-8),riskPass=int(p['dd']<=c['dd']+1e-8),winPass=int(p['move']-p['mw']<c['move']-c['mw']) if m=='double' else None))
csvout('保护规则检查',flags)
daily=[]
for k,v in days.items():
    t=datetime.fromisoformat(A[k]['start'])
    for i,z in enumerate(v[1:]):daily.append(dict(id=k,day=(t+timedelta(days=i)).date().isoformat(),equity=z))
csvout('每日权益',daily)
data=dict(rules=rules,periods=periods,cases=cases,exits=exitnames,book=A,days=days,attr=[z for z in attribution if z['before']=='C' and z['after']=='L'],windows=windows,monthly=[z for z in monthly if z['id'].startswith('all_')],orders={k:[[z[c] for c in ['opened','s','d','maker','type','reason','net','margin','goal','closed','maxFavBP','fee','slip','fund','gross','off','key']] for z in v] for k,v in O.items() if k in A})
template=(root/'template.html').read_text('utf8')
html=template.replace('/*DATA*/',json.dumps(slim(data),ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('</','<\\/'))
target=dest/'趋势成交与亏损复核.html'
target.write_bytes(html.encode('utf8'))
assert target.read_text('utf8')==html and '/*DATA*/' not in html
print('PASS report',len(A),'accounts',len(orders),'orders',len(rolling),'windows',len(paired),'pairs',len(losses),'loss rows',target.stat().st_size,'bytes')
