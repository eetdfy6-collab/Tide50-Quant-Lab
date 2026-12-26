from pathlib import Path
from datetime import timezone,timedelta,datetime
import json,statistics as st,csv,sys
from collections import defaultdict
def read(f):return json.loads(Path(f).read_bytes())
def cn(t):return datetime.fromtimestamp(int(t)/1000,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def table(name,data):
    f=Path(name+'.csv')
    keys=list(data[0])
    with f.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=keys);w.writeheader();w.writerows(data)
    with f.open('r',encoding='utf-8-sig',newline='') as fp:
        assert len(list(csv.DictReader(fp)))==len(data)
def near(a,b):assert abs(a-b)<1e-6,(a,b)
def med(a):return st.median(a)
def S(a,k):return sum(v[k] for v in a)
def plus(a):return sum(v['net']>0 for v in a)
O=[];A=[];G=[];allz=defaultdict(list)
for prefix in ('main','hold','outside'):
 for extra in ('','-retest'):
    z=read(prefix+extra+'.json')
    for t in z['records']:
        near(t['net'],t['q']*(t['exitPrice']-t['price'])-t['fee']+t['fund'])
        near(t['goal'],max(.8*t['margin'],4))
        assert t['margin']<=.05*t['eq']+1e-7 and t['exit']>t['entry']>t['signal']
        if t['why']=='主动止盈':assert t['net']>=t['goal']-1e-7
        if t['n'][0]=='R':assert t['reason']!='retest'
        allz[t['id']].append(t)
        if t['g']!='probe':O.append(t)
    for a in z['out']:
        rows=allz[a['id']]
        near(S(rows,'net'),a['net']);near(S(rows,'fee'),a['fees']);near(S(rows,'fund'),a['funding'])
        assert len(rows)==a['count'] and plus(rows)==a['w']
        if a['g']=='probe':continue
        assert a['ticks']==21600 and a['why']=='15 天到期'
        A.append(a)
assert len(set(r['id'] for r in A))==len(A)==530
table('模拟户逐笔',O);table('独立15天',A)
D=[]
for title,groups in [('两个长段',('dev','check')),('全部',('dev','check','outside','hold','recent')),('2025',['dev']),('2026年1至11月',['check']),('2024年10至11月',['outside']),('2024年12月',['hold']),('2026年12月1至15日',['recent'])]:
 for name in ['A','B','R','F','T','A2','B2','R2','F2','T2']:
    v=[a for a in A if a['g'] in groups and a['n']==name]
    count=S(v,'count');gain=[a['net'] for a in v]
    G.append(dict(时段=title,版本=name,期数=len(v),盈利期=plus(v),亏损期=sum(r<0 for r in gain),余额中位数=med(gain)+100,最差余额=min(gain)+100,最高回撤百分比=max(a['dd'] for a in v),开仓=count,赢=S(v,'w'),净胜率百分比=100*S(v,'w')/count,主动止盈=S(v,'tp'),每期平均手续费=S(v,'fees')/len(v),返还65后余额中位数=100+med(a['net']+a['fees']*.65 for a in v),每期平均净利=st.mean(gain),BTC空单=S(v,'btc'),BTC空赢=S(v,'bw')))
    if title=='两个长段' and name in ('A','R','B','T','F','A2','R2'):print(name,*[round(i,3) for i in list(G[-1].values())[2:]])
    v=[r for r in O if r['g'] in groups and r['n']==name]
    for k in ['reason','why','s']:
     for val in sorted(set(t[k] for t in v)):
        y=[t for t in v if t[k]==val]
        D.append(dict(时段=title,版本=name,分组=k,取值=val,笔数=len(y),盈利=plus(y),胜率=100*plus(y)/len(y),每笔平均净额=S(y,'net')/len(y),每笔等额500U平均净额=st.mean(t['net']*5/t['margin'] for t in y)))
table('15天复核',G);table('按信号复核',D)
print('PASS Cloud replay',len(A),'complete independent account runs,',len(O),'rows')
snaps=[read(p) for p in sorted(Path('snapshots').glob('*.json'))]
l=snaps[-1];b=l['ledger'][0]
rec=read('main.json')['checks'][0]
near(rec['v'],b['ratio']);near(rec['er'],b['er']);near(rec['edges']['B'],b['edge']);assert rec['bar']==b['signal']
m=read('minutes/checked.json')
assert m['begin']==b['signal'] and m['end']==l['last']//60000*60000
m0=m['m'];assert len(m0)==len(m['t'])
for a in [m0,m['t']]:
 assert all(v[-1]=='1' and int(v[0])==m['begin']+j*60000 for j,v in enumerate(a))
assert all(float(c[2])<rec['level'] for c in m0[1:53])
assert float(m0[53][2])>=rec['level'] and all(float(c[4])>rec['level'] for c in m0[54:59])
assert b['t']//60000==int(m0[54][0])//60000
after=[r for r in m0 if int(r[0])+60000>b['t']]
high=max(after,key=lambda c:float(c[2]));low=min(after,key=lambda c:float(c[3]))
assert b['stop']>float(high[2]) and b['take']<float(low[3])
print('PASS live match',cn(b['t']),rec['level'],cn(m['end']),high[2],cn(high[0]),low[3],cn(low[0]))
out=[]
for d in snaps:
 p=d['positions']['BTCUSDT'];mark=d['quotes']['BTCUSDT']
 near(d['eq'],100+d['funding']-d['fees']+p['q']*(mark['price']-p['entry']))
 out.append(dict(采样=cn(d['last']),标记价=mark['price'],最新成交价=mark['trade'],持仓权益=d['eq'],已结资金=d['funding'],开仓费=d['fees'],累计采样=d['count'],累计问题=d['issues'],提示=d['warning'],以太状态=d['status']['ETHUSDT']))
table('实际采样',out)
interval=[t[0]-q[0] for q,t in zip(l['curve'],l['curve'][1:])]
print('SNAP',len(snaps),sum(a['最新成交价']==None for a in out),'missing',cn(l['last']),l['eq'],l['count'],l['issues'],l['volume'],len(interval),med(interval),max(interval),l['fallback'],l['dd'],l['positions'])
