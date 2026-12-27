"""Post-hoc decomposition, same filled U trades. No change to replay."""
from common import *
with open('regime/逐笔.csv',encoding='utf-8-sig')as f:
 a=[r for r in csv.DictReader(f)if r['n']=='U' and r['g']in years]
path={i['信号']:i for i in load('方向与退出')}
tape={i['signal']:i for i in load('订单流明细')if i['g']in years}
assert len(tape)==76
b=[]
for i in a:
 i['等额成本']=5*(float(i['fee'])+float(i['slip'])-float(i['fund']))/float(i['margin'])
 near(float(i['折算毛'])-i['等额成本'],float(i['fixed']))
 if i['type']!='fast' or i['signal'] not in path:continue
 r=path[i['signal']];near(float(r['原净额']),float(i['net']))
 t=tape[i['signal']];assert t['可判']=='1' and t['校验']in ('通过','缺档')
 up=min(float(t[v]) for v in ('last','now'))>=float(t['c'])
 assert up==(r['状态']=='回升')
 k=float(i['current'])>=float(i['median']);d=int(i['d96'])
 assert int(i['d24'])==-1
 hit=t['退出']=='1'
 unknown=up and t['校验']!='通过' and float(t['六分净额'])<=0
 assert not(hit and unknown)
 b.append(dict(段=i['g'],信号=i['signal'],波幅='未缩' if k else '收缩',同向96=d,环境通过=int(k and d<=0),前五分=r['状态'],后续=r['后续'],原单净额=i['net'],等额=i['fixed'],等额毛=i['折算毛'],等额成本=i['等额成本'],交易对账=t['校验'],卖多未跌可退=int(hit),未知可退=int(unknown),同仓差=t['同仓差'],折算差=t['折算差']))
assert len(b)==len(path)==69
export('环境逐单',b)
out=[];bounds=[];overall=[]
for g in years+['四段']:
 pool=[r for r in b if g=='四段' or r['段']==g]
 for title,fn in [('全体',lambda r:'共计'),('波幅',lambda r:r['波幅']),('环境通过',lambda r:r['环境通过']),('同向96',lambda r:r['同向96'])]:
  for key,x in group(pool,fn).items():
   out.append(dict(段=g,分法=title,组=key,笔数=len(x),后续下跌=sum(i['后续']=='跌'for i in x),原盈利=wins(x,'原单净额'),等额平均=avg(x,'等额'),等额毛均=avg(x,'等额毛'),等额成本均=avg(x,'等额成本')))
 hit=[i for i in pool if i['卖多未跌可退']]
 unk=[i for i in pool if i['未知可退']]
 m=dict(段=g,可判=len(pool),量价通过=sum(r['交易对账']=='通过' for r in pool),触发=len(hit),缺档可能触发=len(unk))
 for key in ['同仓差','折算差']:
  v=tot(hit,key);z=[float(i[key])for i in unk]
  m.update({key:v,key+'下界':v+sum(min(k,0)for k in z),key+'上界':v+sum(max(k,0)for k in z)})
 bounds.append(m)
 x=periods(a,g)
 for k,z in [('全账户',x),('ETH快速空',[i for i in x if i['type']=='fast']),('其余交易',[i for i in x if i['type']!='fast'])]:
  overall.append(dict(段=g,分组=k,笔数=len(z),盈利=wins(z),净额合计=tot(z),等额毛均=avg(z,'折算毛'),等额成本均=avg(z,'等额成本'),等额净均=avg(z,'fixed'),等额净合计=tot(z,'fixed')))
export('环境分组',out);export('缺档边界',bounds);export('全户归因',overall)
for fld in ['波幅','环境通过']:
 q={}
 for g in ['y25','y26']:
  v=[i for i in out if i['分法']==fld and i['段']==g]
  q[g]={i['组']:(i['笔数']/sum(j['笔数'] for j in v),i['等额平均'])for i in v}
 left,right=q.values();assert set(left)==set(right)
 mix=sum((right[k][0]-x)*(y+right[k][1])/2 for k,(x,y)in left.items())
 inside=sum((right[k][1]-y)*(x+right[k][0])/2 for k,(x,y)in left.items())
 near(mix+inside,avg([i for i in b if i['段']=='y26'],'等额')-avg([i for i in b if i['段']=='y25'],'等额'))
 print(fld,mix,inside)
 if fld=='波幅':changes=[]
 changes.append(dict(分法=fld,组别占比变化=mix,同组表现变化=inside,单笔变化=mix+inside))
export('跨年分解',changes)
print(bounds[-1])
print('PASS regime attribution',len(a),len(b),len(out))
