from pathlib import Path
from collections import defaultdict
import csv,sys,statistics as st,io,numpy as np,json
root=Path('regime')
def load(name):
 with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def emit(path,data):
 p=root/path
 if '--check' not in sys.argv:p.write_bytes(data)
 assert p.read_bytes()==data,path
def export(name,rows):
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
 emit(name+'.csv',b.getvalue().encode('utf-8-sig'))
def group(rows,key):
 out=defaultdict(list)
 for i in rows:out[key(i)].append(i)
 return out
def tot(rows,k='net'):return sum(float(i[k]) for i in rows)
def avg(rows,k='fixed'):return tot(rows,k)/len(rows) if rows else None
def wins(rows):return sum(float(i['net'])>0 for i in rows)
def ratio(x,d):return 100*x/d if d else None
def close(a,b):assert abs(a-b)<1.e-6,(a,b)
years=['y23','y24','y25','y26'];align=['align20'+g[-2:] for g in years];old='BUVTHLQNPJXZ';more='ALKRSF'
def ref(n):
 if n[0]=='s':return '敏感性',n[1:]
 if n[0]=='c':return '反证',n[1:]
 return '',n
names={'B':'B 上轮对照','U':'U 研究基准','V':'V 回避72小时逆向','T':'T 仅72小时顺势','H':'H 回避24小时逆向','L':'L 回避96小时逆向','Q':'Q 单币效率与方向','N':'N 仅振幅不缩','P':'P 72小时＋振幅','J':'J 同涨跳空单','X':'X 只开多','Z':'Z 只开空','sA':'24小时＋振幅','sL':'96小时＋振幅','sK':'P 提早1小时判','sR':'P 振幅12小时','sS':'P 振幅18小时','sF':'仅顺势＋振幅','cK':'96小时提早1小时判','cS':'96小时振幅18小时'}
main=load('账户');sens=load('敏感性账户')
t=load('逐笔');filtered=load('敏感性逐笔')
ac=group(main,lambda i:(i['g'],i['n']));ac2=group(sens,lambda i:(i['g'],i['n']))
def one(n,g='carry',k='eq'):
 table=ac2 if n.startswith('s') else ac
 a=table[g,ref(n)[1]];assert len(a)==1,(g,n)
 return float(a[0][k])
z=group(t,lambda i:(i['g'],i['n']));z2=group(filtered,lambda i:(i['g'],i['n']))
def fetch(g,n):
 return (z2 if n.startswith('s') else z)[g,ref(n)[1]]
monthly=group(load('连续月末'),lambda r:r['方案'])
m2=group(load('敏感性连续月末'),lambda r:r['方案'])
def countm(n):return (m2 if n.startswith('s') else monthly)[ref(n)[1]]
def stats(q):
 return dict(交易=len(q),盈利=wins(q),净胜率=ratio(wins(q),len(q)),毛额=tot(q,'gross'),手续费=tot(q,'fee'),滑点=tot(q,'slip'),资金费=tot(q,'fund'),净额=tot(q),笔均=avg(q,'net'),折算净额=tot(q,'fixed'),折算笔均=avg(q),折算毛均=avg(q,'折算毛'),止损=sum(i['why']=='止损' for i in q),主动止盈=sum(i['why']=='主动止盈' for i in q))
cross=[];reason=[];keys={};concentrate=[];changes=[]
for name in list(old)+['s'+i for i in more]:
 for suffix in ('','2'):
  n=name+suffix
  u=fetch('carry',n);c=countm(n)
  assert len(c)==23 and sum(int(i['开单']) for i in c)==len(u)
  q=stats(u)
  q.update(期末=one(n),最大回撤=one(n,k='dd'),最低权益=one(n,k='low'),月均开单=len(u)/23,最高月单=max(int(i['开单']) for i in c),最低月单=min(int(i['开单']) for i in c),盈利月=sum(float(i['变动'])>0 for i in c),持仓时间=one(n,k='持仓百分比'),双仓时间=one(n,k='双仓百分比'),返还65期末=one(n,k='reb'),返还65胜率=ratio(sum(float(i['net'])+.65*float(i['fee'])>0 for i in u),len(u)))
  for g in years+align+['recent','next']:
   q[g]=one(n,g)
  keys[n]=dict(代码=n,方案=names[name],**q);cross.append(keys[n])
  for g in years+['carry','recent']:
   rows=fetch(g,n)
   close(100+tot(rows),one(n,g))
   for col in ['币种方向','分类','环境','方向关系','波动','P准入','组合','汇总']:
    by=group(rows,lambda i:i['方向关系']+'/'+i['波动'] if col=='组合' else '全部' if col=='汇总' else i[col])
    for k,p in by.items():
     reason.append(dict(名称=n,区间=g,分组=col,分类名=k,**stats(p)))
   if n not in ('U','V','N','P','sL','U2','P2','sL2'):continue
   day=group(rows,lambda i:i['signal'][:10]);best=max(day,key=lambda k:tot(day[k]))
   concentrate.append(dict(代码=n,区间=g,最佳日=best,笔数=len(day[best]),当日贡献=tot(day[best]),其他交易=tot(rows)-tot(day[best]),十二月贡献=tot([i for i in rows if i['entry'][5:7]=='12'])))
   if name=='U':continue
   k=lambda i:(i['signal'],i['s'],i['type'],i['d'],i['setup'])
   source=fetch(g,'U'+suffix)
   first={k(i):i for i in source};last={k(i):i for i in rows}
   assert len(first)==len(source) and len(last)==len(rows)
   bins=defaultdict(list)
   for token in sorted(set(first)|set(last)):
    i=first.get(token);j=last.get(token)
    cat='增加' if not i else '跳过' if not j else '改时' if i['entry']!=j['entry'] or i['exit']!=j['exit'] else '同刻'
    bins[cat].append((float(j['net']) if j else 0)-(float(i['net']) if i else 0))
   row=dict(方案=n,区间=g)
   for k in ['增加','跳过','改时','同刻']:
    row[k+'数']=len(bins[k]);row[k+'影响']=sum(bins[k])
   row.update(避开亏损=sum(x>0 for x in bins['跳过']),错过盈利=sum(x<0 for x in bins['跳过']),总差=sum(map(sum,bins.values())))
   close(row['总差'],tot(rows)-tot(source));changes.append(row)
export('跨年总览',cross);export('分组归因',reason);export('盈利集中',concentrate);export('换单影响',changes)
def split(b,c,fn,tag,col):
 x=group(b,fn);y=group(c,fn);r=[]
 for k in sorted(set(x)|set(y)):
  u=x[k];v=y[k]
  left=avg(u) if u else avg(v);right=avg(v) if v else avg(u)
  p=len(u)/len(b);q=len(v)/len(c)
  r.append(dict(比较=tag,分法=col,组=k,早笔数=len(u),晚笔数=len(v),早均=avg(u),晚均=avg(v),构成变化=(q-p)*(left+right)/2,组内变化=(p+q)*(right-left)/2,贡献=q*right-p*left))
 close(tot(r,'构成变化')+tot(r,'组内变化'),avg(c)-avg(b));return r
dec=[];early=fetch('y23','U')+fetch('y24','U');late=fetch('y25','U')+fetch('y26','U')
for tag,b,c in [('早晚',early,late),('23到25',fetch('y23','U'),fetch('y25','U')),('24到25',fetch('y24','U'),fetch('y25','U')),('25到26',fetch('y25','U'),fetch('y26','U'))]:
 for col in ['环境','波动','组合','分类','币种方向']:
  dec+=split(b,c,lambda i:i['方向关系']+'/'+i['波动'] if col=='组合' else i[col],tag,col)
export('跨年变化拆分',dec)
def testgroup(g,b,seed):
 draw=np.random.default_rng(seed)
 z=[i for i in b if i['P准入']=='1'];y=[i for i in b if i['P准入']=='0']
 if not z or not y:return
 t=np.zeros(10000);obs=tot(z,'fixed')
 for k,rows in sorted(group(b,lambda i:(i['g'],i['币种方向'])).items()):
  m=sum(i['P准入']=='1' for i in rows)
  if m==0:continue
  x=np.array([float(i['fixed']) for i in rows])
  order=draw.random((len(t),len(x))).argsort(axis=1)[:,:m]
  t+=x[order].sum(axis=1)
 low,high=np.quantile(t,[.025,.975])
 p=dict(区间=g,原笔数=len(b),保留=len(z),排除=len(y),保留均=avg(z),排除均=avg(y),均差=avg(z)-avg(y),保留净额=obs,随机均值=t.mean(),随机低=low,随机高=high,随机达到比例=100*np.mean(t>=obs-1e-7))
 for length,name in [(10,'日'),(7,'月')]:
  cluster=group(b,lambda i:i['entry'][:length])
  def encode(q):
   x=[i for i in q if i['P准入']=='1'];y=[i for i in q if i['P准入']=='0']
   return tot(x,'fixed'),len(x),tot(y,'fixed'),len(y)
  x=np.array([encode(q) for q in cluster.values()])
  sums=draw.multinomial(10000//10000*len(x),np.full(len(x),1/len(x)),size=10000)@x
  valid=sums[(sums[:,1]>0)&(sums[:,3]>0)]
  v=valid[:,0]/valid[:,1]-valid[:,2]/valid[:,3]
  p[name+'组']=len(x);p[name+'有效']=len(v);p[name+'低'],p[name+'高']=np.quantile(v,[.025,.975])
 return p
comparison=[testgroup(g,fetch(g,'U'),527+j) for j,g in enumerate(years+['recent','carry'])]
comparison.extend(testgroup(g,b,912+j) for j,(g,b) in enumerate([('早合计',early),('晚合计',late),('合计',early+late)]))
export('随机少开对照',comparison)
if __name__=='__main__':
 print('PASS statistics',len(keys),len(reason),len(dec),len(changes))
 print('Means',avg(early),avg(late))
 for col in ['环境','组合','分类']:
  b=[r for r in dec if r['比较']=='早晚' and r['分法']==col]
  print(col,tot(b,'构成变化'),tot(b,'组内变化'),[(i['组'],round(i['贡献'],3))for i in b])
 for r in comparison:print(r['区间'],*[round(r[k],3) for k in ['保留均','排除均','随机达到比例','日低','日高','月低','月高']])
 for n in ['P','sL']:print(keys[n])
