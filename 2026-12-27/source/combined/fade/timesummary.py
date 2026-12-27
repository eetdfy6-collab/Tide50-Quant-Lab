from common import *
base=load('时间账户');extra=load('额外时间账户');rows=load('时间原单');exits=load('时间换单')
month=load('时间连续月末');groups=group(base+extra,lambda r:(r['g'],r['n']))
def acc(n,g='carry'):
 a=groups[g,n];assert len(a)==1;return a[0]
def amt(n,g='carry',key='eq'):return float(acc(n,g)[key])
overview=[];details=[];diff=[]
for n in ['U','L']:
 for k,title in [('','原版'),('H','1小时'),('J','3小时'),('K','6小时'),('X','3小时再晚1分')]:
  v=n+k;b=acc(v)
  m=[i for i in month if i['方案']==v]
  assert len(m)==23 and sum(int(r['开单']) for r in m)==int(b['count'])
  assert len(groups['month',v])==45
  overview.append(dict(版本=v,时长=title,**{g:amt(v,g) for g in years},连续期末=amt(v),最大回撤=amt(v,key='dd'),双倍期末=amt(v+'2'),双倍回撤=amt(v+'2',key='dd'),开单=b['count'],盈利=b['win'],净胜率=b['胜率'],合计=b['net'],笔均=b['均额'],持仓百分比=b['持仓百分比'],双仓百分比=b['双仓百分比'],月均=int(b['count'])/23,月最多=max(int(i['开单'])for i in m),近期=amt(v,'recent'),额外全段=amt(v,'early22'),盈利月=sum(float(z['eq'])>100 for z in groups['month',v])))
  if not k:continue
  for g in years+['四段','carry','recent']:
   x=[r for r in periods(rows,g) if r['n']==n and r['规则']==k]
   hit=[r for r in x if int(r['触发'])]
   d=dict(版本=v,段=g,可检查=len(x),触发=len(hit),触发原亏=len(hit)-wins(hit),误拦=wins(hit),改善=wins(hit,'同仓变化'),原净额=tot(hit),新净额=tot(hit,'如退出净额'),原手数变化=tot(hit,'同仓变化'),等额变化=tot(hit,'等额变化'))
   d.update(bootstrap(hit,'等额变化',632))
   details.append(d)
   if v=='UJ' and g in ('四段','carry'):print(d)
  y=[i for i in exits if i['版本']==v and i['段']=='carry']
  near(tot(y,'变化'),amt(v)-amt(n))
  for name,z in group(y,lambda i:i['分类']).items():
   diff.append(dict(版本=v,分类=name,笔数=len(z),原赢=wins(z,'原净额'),新赢=wins(z,'新净额'),净变化=tot(z,'变化'),等额变化=tot(z,'等额变化')))
for n,z in [('时间比较',overview),('时间判定汇总',details),('时间变化分解',diff)]:export(n,z)
print('PASS time comparisons',len(overview),len(details),len(diff))
