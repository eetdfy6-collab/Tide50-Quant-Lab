from common import *
a=load('停开账户')+load('额外停开账户');changes=load('停开换单');months=load('停开连续月末')
g=group(a,lambda i:(i['g'],i['n']))
def acc(n,j='carry'):
 z=g[j,n];assert len(z)==1
 return z[0]
def amount(n,j='carry',k='eq'):return float(acc(n,j)[k])
rows=[];effects=[];leave=[];contrast=[]
for n in ['U','UC','UG','L','LC','LG']:
 b=acc(n);m=[r for r in months if r['方案']==n]
 assert len(m)==23 and sum(int(i['开单'])for i in m)==int(b['count'])
 assert len(g['month',n])==45
 rows.append(dict(版本=n,**{j:amount(n,j)for j in years},连续期末=amount(n),最大回撤=amount(n,k='dd'),双倍期末=amount(n+'2'),双倍回撤=amount(n+'2',k='dd'),开单=b['count'],盈利=b['win'],净胜率=100*int(b['win'])/int(b['count']),月均=int(b['count'])/23,最多=max(int(i['开单'])for i in m),达40月=sum(int(i['开单'])>=40 for i in m),近期=amount(n,'recent'),额外全段=amount(n,'early22'),清洁盈利段=sum(float(i['eq'])>100 for i in g['winter',n]),快空=b['fast'],快空盈利=b['fastWins'],快空净额=b['fastNet']))
 if len(n)==1:continue
 for suffix in ('','2'):
  code=n+suffix;base=n[0]+suffix
  for j in years+['carry','recent']:
   z=[i for i in changes if i['版本']==code and i['段']==j]
   diff=amount(code,j)-amount(base,j);near(diff,tot(z,'变化'))
   for k,v in group(z,lambda i:i['分类']).items():
    effects.append(dict(版本=code,段=j,分类=k,笔数=len(v),原盈利=wins(v,'原净额'),新盈利=wins(v,'新净额'),原净额=tot(v,'原净额'),新净额=tot(v,'新净额'),变化=tot(v,'变化')))
   v=[r for r in z if r['分类']=='跳过'];f=[r for r in z if r['分类']=='新增']
   contrast.append(dict(版本=code,段=j,原余额=amount(base,j),新余额=amount(code,j),改善=diff,跳过=len(v),跳过贡献=tot(v,'变化'),新增=len(f),新增贡献=tot(f,'变化'),共存贡献=diff-tot(v,'变化')-tot(f,'变化')))
   if j=='carry':
    x=group(z,lambda r:r['信号'][:10])
    best=max(x,key=lambda k:tot(x[k],'变化'))
    leave.append(dict(版本=code,变化=diff,贡献最大日=best,该日变化=tot(x[best],'变化'),剔除当日账面差额=diff-tot(x[best],'变化')))
for k,b in [('停开比较',rows),('停开分解',effects),('停开分年',contrast),('停开集中度',leave)]:export(k,b)
print('PASS skip comparisons',len(rows),len(effects),len(contrast))
