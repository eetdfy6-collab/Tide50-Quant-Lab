from common import *
a=load('账户');tr=load('交易');orig=load('原单对照');month=load('连续月末')
u=[i for i in orig if i['n']=='U']
base=periods(u,'四段')
assert len(base)==len(set(i['signal']for i in base))==76 and len(active(base))==69
assert all(i['T']==i['A']==i['V'] for i in active(base))
alerts=[]
for k in 'APTV':alerts+=summary(active(u),k,k)
export('判定汇总',alerts)
matched=[];effects=[];alltr=group(tr,lambda i:(i['g'],i['n']))
allac=group(a,lambda i:(i['g'],i['n']))
def acc(n,g='carry'):
 v=allac[g,n];assert len(v)==1
 return v[0]
def amount(n,g='carry',k='eq'):return float(acc(n,g)[k])
def get(g,n):return alltr[g,n]
def label(r):return r['s'],r['signal'],r['type'],r['d'],r['setup']
for g in years+['recent','carry']:
 for n in ('U','L'):
  for suf in ('','2'):
   for k in ('A','D','P','T','V','B'):
    v=n+k+suf
    b={label(r):r for r in get(g,n+suf)};q={label(r):r for r in get(g,v)}
    assert len(b)==len(get(g,n+suf)) and len(q)==len(get(g,v))
    entries=[]
    for key in sorted(set(b)|set(q)):
     x=b.get(key);y=q.get(key)
     why='新增' if not x else '跳过' if not y else '更改入场' if x['entry']!=y['entry'] else '预警退出' if y['why'] in ('半程失效','延迟失效') else '其他离场变化' if x['exit']!=y['exit'] else '同进同出'
     r=dict(段=g,版本=v,币=key[0],信号=key[1],类型=key[2],分类=why,原净额=float(x['net']) if x else 0.,新净额=float(y['net']) if y else 0.,
       原等额=float(x['fixed']) if x else 0.,新等额=float(y['fixed']) if y else 0.,原入场=x['entry'] if x else '',新入场=y['entry'] if y else '',原退出=x['exit'] if x else '',新退出=y['exit'] if y else '')
     r.update(净额变化=r['新净额']-r['原净额'],等额变化=r['新等额']-r['原等额'])
     entries.append(r);matched.append(r)
    near(tot(entries,'净额变化'),amount(v,g)-amount(n+suf,g))
    for typ,rows in group(entries,lambda j:j['分类']).items():
     effects.append(dict(段=g,版本=v,分类=typ,笔数=len(rows),原赢=wins(rows,'原净额'),新赢=wins(rows,'新净额'),净额变化=tot(rows,'净额变化'),等额变化=tot(rows,'等额变化')))
export('同信号变化',matched);export('换单影响',effects)
focus=[]
for i in active(base):
 if i['A']=='1':
  focus.append({k:i[k] for k in 'signal entry exit why edge c half last now num share 六分净额 net 同仓差 折算差 后续上涨 后续空净额'.split()})
export('七笔预警',focus)
catnames={'':'原版','A':'半程＋时长和量','V':'半程＋量','T':'半程＋时长','P':'半程价格','D':'半程联合延迟','B':'延迟开仓'}
stats=[]
for n in ['U','L']:
 for k in catnames:
  v=n+k;r=acc(v);c=[i for i in month if i['方案']==v];assert len(c)==23 and sum(int(i['开单'])for i in c)==int(r['count'])
  b=allac['month',v];assert len(b)==45
  stats.append(dict(版本=v,方法=catnames[k],**{g:amount(v,g)for g in years},连续期末=amount(v),最大回撤=amount(v,k='dd'),双倍期末=amount(v+'2'),双倍回撤=amount(v+'2',k='dd'),开单=r['count'],盈利=r['win'],净胜率=r['胜率'],笔均=r['均额'],合计=r['net'],快空净额=r['fastNet'],其余净额=float(r['net'])-float(r['fastNet']),持仓百分比=r['持仓百分比'],双仓百分比=r['双仓百分比'],月均=int(r['count'])/23,最多=max(int(i['开单'])for i in c),最少=min(int(i['开单'])for i in c),近期25天=amount(v,'recent'),重置45月盈利=sum(float(i['eq'])>100 for i in b),空月=sum(i['count']=='0' for i in b)))
export('方案比较',stats)
wait=[];obs=load('五分钟判定')
for g in years+['carry','recent']:
 for n in ('U','L'):
  v=n+'B'
  actions=[i for i in obs if i['g']==g and i['n']==v]
  for name,rows in group(actions,lambda i:i['result']).items():
   a={i['signal'] for i in rows}
   oldrows=[i for i in get(g,n)if i['signal']in a and i['type']=='fast']
   newrows=[i for i in get(g,v)if i['signal']in a and i['type']=='fast']
   wait.append(dict(段=g,版本=v,结果=name,信号=len(a),基准成交=len(oldrows),基准盈利=wins(oldrows),基准净额=tot(oldrows),本版成交=len(newrows),本版盈利=wins(newrows),本版净额=tot(newrows)))
export('延迟开仓',wait)
if __name__=='__main__':
 for r in effects:
  if r['段']=='carry' and r['版本']in ['UA','UB','LB']:print(r)
 for r in stats:
  if r['版本']in ['U','UA','UB','L','LA','LB']:print(r)
 print('PASS comparisons',len(stats),len(matched),len(focus))
