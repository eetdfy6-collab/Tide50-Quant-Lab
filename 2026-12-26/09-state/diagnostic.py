from summary import *
import random
diag=[];matched=[]
for g,pre in [('check','history'),('hold','hold')]:
 z=at(g,'R')
 r=rd('out/'+pre+'-placebo.csv');assert len(r)==501
 for k in ('net','count','dd','low','w'):eq(f(r[0],k),f(z,k))
 r=r[1:]
 diag.append([labels[g],int(z['count']),f(z),len(r),median(f(x,'count') for x in r),median(f(x) for x in r),sum(f(x)>=f(z) for x in r),wins(r)])
 epoch=datetime(1970,1,1,8)
 ms=lambda k:int((datetime.fromisoformat(z[k])-epoch).total_seconds()*1000)
 lo,hi=ms('start'),ms('end')
 eligible=[v for v in signals.values() if lo<=int(v['t'])<hi and v['exit'] and int(v['exit'])<hi and v['why']!='END']
 rng=random.Random(20261226)
 for kind in ['R','B','A','C','D','E']:
  keep=[v for v in eligible if v[kind]=='1']
  b=co.defaultdict(list);sample=co.Counter()
  for v in eligible:
   tag=(v['date'][:7],v['s'],v['side'])
   b[tag].append(f(v,'bp'));sample[tag]+=int(v[kind])
  count=sum(sample.values());assert count==len(keep)
  observed=tot(keep,'bp')/count
  trials=[]
  for _ in range(5000):
   trials.append(sum(sum(rng.sample(b[tag],n)) for tag,n in sample.items() if n)/count)
  trials.sort()
  matched.append([labels[g],kind,count,observed,median(trials),trials[125],trials[4874],sum(t>=observed for t in trials),observed-median(trials)])
  if kind in ['R','B']:print('MATCHED',matched[-1])
table('随机账户对照','区间 模型成交数 模型净利 次数 随机成交数中位 随机净利中位 不低于模型次数 随机盈利次数',diag)
table('同量抽样对照','区间 规则 笔数 每笔净基点 随机中位 随机下界2.5% 随机上界97.5% 五千次中不低于规则次数 相比随机中位',matched)
print('PASS controls',len(diag)*500,len(matched)*5000)
