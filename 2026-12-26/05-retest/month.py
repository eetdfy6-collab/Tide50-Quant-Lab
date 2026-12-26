from common import *
import statistics as st,csv,io,datetime as dt,collections as co
def rows(f):
 with open(f,encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def save(n,h,a):
 b=io.StringIO(newline='');w=csv.writer(b);w.writerow(h.split())
 for v in a:
  assert len(v)==len(h.split())
  w.writerow([round(x,6) if isinstance(x,float) else x for x in v])
 put('reports/'+n+'.csv',b.getvalue().encode('utf-8-sig'))
q=co.defaultdict(list)
for r in rows('out/30days.csv'):
 n=r['model'];c=r['cost']
 assert dt.datetime.fromisoformat(r['to'])-dt.datetime.fromisoformat(r['from'])==dt.timedelta(days=30)
 for k in ['ending','pnl','low','dd','marginHead','fees','slip']:r[k]=float(r[k])
 for k in ['wins','opens','stoploss','takeprofit']:r[k]=int(r[k])
 assert abs(r['ending']-100-r['pnl'])<.000001
 assert r['marginHead']>0 and 0<r['low']<=min(100,r['ending'])+.000001 and r['dd']>=100-r['low']-.000001
 if r['opens']:assert abs(100*r['wins']/r['opens']-float(r['winrate']))<.00001
 else:assert not r['winrate']
 q[n,c].append(r)
assert len(q)==10
z=[];a=[];w=[]
for (n,c),t in q.items():
 name='双倍' if c=='double' else '基准'
 assert [v['from'] for v in t]==[(dt.datetime(2025,5,1)+dt.timedelta(days=i)).strftime('%Y-%m-%d %H:%M') for i in range(572)]
 e=[i['ending'] for i in t];l=[i['low'] for i in t]
 worst=t[e.index(min(e))];lowest=t[l.index(min(l))]
 y=[n,name,len(t),sum(i>100 for i in e),sum(i<100 for i in e),sum(i['opens']==0 for i in t),st.median(e),min(e),worst['from'],min(l),lowest['from'],sum(i<70 for i in l),sum(i<50 for i in l),sum(i<70 for i in e),sum(i<50 for i in e),max(i['opens'] for i in t),sum(i['opens']>=40 and i['wins']*4>=i['opens']*3 for i in t)]
 z.append(y);print(*y)
 for v in t:
  a.append([n,name]+[v[k] for k in 'from to opens wins winrate pnl ending low dd btcshort stoploss takeprofit fees slip funding'.split()])
  if v['from'] in {worst['from'],lowest['from']}:w.append(a[-1])
save('30天启动风险','组别 成本 窗口 盈利 亏损 零交易 期末中位 最差期末 最差期末起日 盘中最低 最低起日 中途低于70 中途低于50 期末低于70 期末低于50 最多开仓 40单且75胜率',z)
title='组别 成本 起始 截止 开仓 净胜 净胜率百分比 净利 期末 盘中最低 最大回撤百分比 BTC空 硬止损 主动止盈 手续费 滑点 净资金费'
save('30天逐次启动',title,a);save('30天最差窗口',title,w)
print('PASS 30D',len(a))
