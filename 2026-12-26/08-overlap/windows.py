from analyse import *
w=rd('windows')
assert len(w)==12456
rows=[];regroup=[];normalized=[]
for n in names:
 for m in ['base','double']:
  z=[v for v in w if v['n']==n and v['m']==m]
  if z:
   assert len(z)==692
   for i,v in enumerate(z):
    begin=dt.datetime(2025,1,1)+dt.timedelta(days=i)
    assert v['from']==str(begin)[:16] and v['to']==str(begin+dt.timedelta(days=30))[:16]
    same(val(v,'end'),100+val(v))
    assert 0<val(v,'low')<=min(100,val(v,'end'))+.00001
   for j in [1,30]:
    b=z[::j];low=min(b,key=lambda r:val(r,'end'))
    rows.append([n,m,'滚动' if j==1 else '不重叠',len(b),won(b),sum(val(r)<0 for r in b),sum(int(r['count'])==0 for r in b),st.median(val(r,'end') for r in b),val(low,'end'),low['from'],min(val(r,'low') for r in b),max(val(r,'dd') for r in b),max(int(r['count']) for r in b),sum(int(r['count'])>=40 and int(r['w'])>=.75*int(r['count']) for r in b)])
  a=[v for v in mo if v['n']==n and v['m']==m]
  regroup.append([n,m,sum(int(v['count']) for v in a),sum(int(v['w']) for v in a),sum(int(v['count'])>=40 for v in a),sum(val(v,'raw')>0 for v in a),won(a),sum(val(v,'reb60')>100 for v in a),sum(val(v,'reb65')>100 for v in a),max(val(v,'reb65') for v in a),st.median(val(v,'end') for v in a)])
  for p in ['full','dev','check','new']:
   for group in ['range','trend']:
    a=[v for v in book(n,p,m) if (v['type']=='range')==(group=='range')]
    if not a:continue
    def bp(k):return st.mean(10000*val(v,k)/val(v,'N') for v in a)
    normalized.append([n,m,periods[p],group,len(a),bp('gross'),bp('fee'),bp('slip'),bp('fund'),bp('net'),bp('net')+.65*bp('fee')])
table('首月风险','版本 成本 取样 区间数 盈利 亏损 无交易 余额中位 最差期末 最差起点 期内最低 最高回撤百分比 最多开仓 同时达标窗口',rows)
table('等权每笔','版本 成本 期间 类型 笔数 毛利BP 手续费BP 滑点BP 资金收支BP 净利BP 返65净利BP',normalized)
table('月度成本检查','版本 成本 重启总数 重启总胜 满40月 毛利正月 净利正月 返60盈利月 返65盈利月 返65最好期末 期末中位',regroup)
for r in rows:
 if r[1]=='base' and r[2]=='滚动':print(*r)
print('PASS rolling',len(w))
