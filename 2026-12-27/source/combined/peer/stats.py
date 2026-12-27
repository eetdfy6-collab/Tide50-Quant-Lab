from pathlib import Path
import json,sys,statistics as st,csv,io,collections,hashlib
root=Path('peer')
def val(v):
 if v=='True':return True
 if v=='False':return False
 if not v:return None
 try:return float(v)
 except ValueError:return v
def read(n):
 with (root/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:return [{k:val(v) for k,v in row.items()} for row in csv.DictReader(f)]
def export(n,rows):
 f=io.StringIO(newline='')
 w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
 p=root/(n+'.csv');data=f.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:p.write_bytes(data)
 assert p.read_bytes()==data
def total(r,k='net'):return sum(i[k] for i in r)
def w(r):return sum(i['net']>0 for i in r)
def pct(n,d):return 100*n/d if d else None
def group(r):return r['g'] if r['g'] in ('carry','month','recent','y23','y24','next') else r['start'][:4]
def idx(z):
 t=collections.defaultdict(list)
 for i in z:t[group(i),i['n']].append(i)
 return t
names=dict(A='上轮基准',X='跳过 BTC 多',Y='跳过 ETH 多',Z='仅做空',P='两币同涨',L='本币领涨',N='前高空间',B='同涨＋空间',T='原量价二试',E='全部二试',J='T 加同涨空间',C='T 加压缩',W='T 加三项',R='E 加三项',H='BTC 等 60 分钟',Q='H 加同涨',K='B 加等 60 分钟',F='A 去快速空',G='B 去快速空',D='B 等破位确认')
codes='AXYZPLNBTEJCWRHQKFGD'
a=read('账户')+read('延时账户')+read('破位账户')
t=read('逐笔')+read('延时交易')+read('破位交易')
m=read('逐月权益')+read('延时月末')+read('破位月末')
assert len(a)==len({r['id'] for r in a})==2320
A=idx(a);R=idx(t);M={n:[r for r in m if r['方案']==n] for n in set(i['n'] for i in a)}
def main(n):return A['carry',n][0]
def rows(n,g='carry'):return R[g,n]
def pos(n,s='',d=1,g='carry'):return [r for r in rows(n,g) if r['s'].startswith(s) and r['d']==d]
sums={};side=[]
for (g,n),z in sorted(A.items()):
 b=R[g,n];e=[r['eq'] for r in z];p=pos(n,g=g)
 assert sum(i['count'] for i in z)==len(b) and abs(sum(e)-100*len(z)-total(b))<1.e-5
 u=dict(区间=g,代码=n,方案=names[n[0]],期数=len(z),期末均值=st.mean(e),期末中位=st.median(e),最差期末=min(e),最低权益=min(i['low'] for i in z),最大回撤=max(i['dd'] for i in z),笔数=len(b),盈利=w(b),净胜率=pct(w(b),len(b)),笔均=total(b)/len(b) if b else None,合计=total(b),多单数=len(p),多单净=total(p),空单净=total(b)-total(p),多单按5折算=total(p,'fixed'),手续费=total(b,'fee'),滑点=total(b,'slip'),资金费=total(b,'fund'),持仓占比=pct(total(z,'held'),total(z,'samples')),双仓占比=pct(total(z,'dual'),total(z,'samples')))
 if g=='carry':
  assert len(M[n])==23
  u.update(月均=len(b)/23,最多=max(i['开单'] for i in M[n]),最少=min(i['开单'] for i in M[n]),盈利月=sum(i['变动']>0 for i in M[n]),月满40=sum(i['开单']>=40 for i in M[n]))
 sums[g,n]=u
 for coin in ('BTC','ETH'):
  for d in (1,-1):
   y=pos(n,coin,d,g)
   for k in sorted(set(i['type'] for i in y)|{'全部'}):
    v=y if k=='全部' else [i for i in y if i['type']==k]
    side.append(dict(区间=g,方案=n,币=coin,方向='多' if d>0 else '空',类型=k,笔数=len(v),盈利=w(v),毛额=total(v,'gross'),费=total(v,'fee'),滑点=total(v,'slip'),资金费=total(v,'fund'),净额=total(v),按5折算=total(v,'fixed'),主动止盈=sum(i['why']=='主动止盈' for i in v)))
def key(i):return i['s'],i['signal'],i['setup'],i['type'],i['d']
def index2(z):
 q={key(i):i for i in z};assert len(q)==len(z);return q
diffs=[];links=[]
for g in ('carry','y23','y24','recent'):
 for n,base in [('B','A'),('G','B'),('D','B'),('X','A'),('H','A')]:
  for suffix in ('','2'):
   x=index2(rows(base+suffix,g));y=index2(rows(n+suffix,g))
   facts=[]
   for k in sorted(set(x)|set(y)):
    i=x.get(k);j=y.get(k);r=i or j
    cat='新增' if not i else '跳过' if not j else '改时' if i['entry']!=j['entry'] or i['exit']!=j['exit'] else '仓位'
    facts.append(dict(区间=g,方案=n+suffix,对照=base+suffix,币=r['s'][:3],方向='多' if r['d']==1 else '空',类型=r['type'],信号=r['signal'],变化=cat,原入=i and i['entry'],新入=j and j['entry'],原出=i and i['exit'],新出=j and j['exit'],原净=i and i['net'],新净=j and j['net'],影响=(j or {}).get('net',0)-(i or {}).get('net',0)))
   links.extend(facts)
   c=dict(区间=g,方案=n+suffix,对照=base+suffix)
   for label in ['跳过','新增','改时','仓位']:
    v=[r for r in facts if r['变化']==label]
    c[label+'数']=len(v);c[label+'影响']=total(v,'影响')
   c.update(避亏=sum(i['变化']=='跳过' and i['原净']<0 for i in facts),误伤=sum(i['变化']=='跳过' and i['原净']>0 for i in facts),总差=total(facts,'影响'))
   assert abs(c['总差']-(total(y.values())-total(x.values())))<1e-6
   diffs.append(c)
def pick(g,n):return next(i for i in diffs if i['区间']==g and i['方案']==n)
focus=[]
for g in ['carry','y23','y24','recent']:
 by=index2(pos('B',g=g))
 for i in pos('A',g=g):
  j=by.get(key(i))
  focus.append(dict(区间=g,币=i['s'][:3],入场=i['entry'],类型=i['type'],退出=i['why'],净额=i['net'],门槛=i['goal'],最高净额=i['peakNet'],曾达标=i['ever'],双币同涨=i['sync'],前高空间=i['space'],原始单按5折算=i['fixed'],B保留=bool(j),B实际净=j and j['net']))
for k,data in [('试验汇总',list(sums.values())),('分币归因',side),('换单影响',diffs),('换单明细',links),('多单核对',focus)]:export(k,data)
if __name__=='__main__':
 for n in 'ABGDXZHQK':
  print(n,[(k,round(sums['carry',n][k],2)) for k in ('净胜率','最多','月均','盈利月','持仓占比','双仓占比','多单净','空单净')])
 for n in 'BGD':print(pick('carry',n))
 print(len(t),len(sums),len(focus))
