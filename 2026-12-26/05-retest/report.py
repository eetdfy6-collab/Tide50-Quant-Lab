from common import *
import csv,json
def read(f):
 with Path(f).open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def get(n):return read('reports/'+n+'.csv')
desc={'joined':'全期连续','hold':'新取5至6月','fresh':'已知7至8月','isolated':'已知9至10月','continuous':'原长段'}
p={'names':{v['编号']:v['方案'] for v in get('方案对照')},'stats':{},'gates':[z for z in get('整月达标') if z['情景']=='基准'],'details':[r for r in get('PW逐笔') if r['区间']==desc['hold']],'limit':get('PW漏单压力'),'windows':get('15日启动'),'book':[],'bounds':[]}
for g in desc:
 daily=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for z in read('out/'+g+'-stats.csv'):
  if z['period']!='all':continue
  k=z['key']
  o={a:round(float(z[a]),7) if z[a] else None for a in 'trades wins wr net end dd low mean raw fees slip fund reb60 reb65 exposed same streak tp minTP nsl sl15 requests filled missed attempts fast btcShort ethShort outOfTape'.split()}
  o.update(start=z['lo'],stop=z['hi'],id=z['n'],curve=[100]);a=100
  for day,v in sorted(daily[k].items()):a+=v;o['curve'].append(round(a,4))
  assert abs(a-o['end'])<.00001
  p['stats'][k]=o
for z in read('out/bounds.csv'):
 g='joined' if z['which']=='all' else 'hold'
 k='_'.join([g,'all',z['n'],z['mode']])
 if z['wick']=='ref' and z['oneSide']=='0':
  for v in ['end','dd']:assert abs(float(z[v])-p['stats'][k][v])<.00001
 label='避免同向重仓' if z['oneSide']=='1' else {'ref':'基准','clip':'约束在成交区间','bad':'不利极值'}[z['wick']]
 p['bounds'].append([desc[g],z['n'],{'base':'基准','double':'双倍'}[z['mode']],label]+[float(z[k]) for k in ['count','w','end','dd','min','same','outside']])
for r in get('连续账户'):
 if r['区间']==desc['joined'] and r['编号']=='PW':p['book'].append([r['月份'],int(r['开仓']),*map(float,[r['期初'],r['月权益变动'],r['期末']])])
assert len(p['names'])==16 and len(p['bounds'])==48 and len(p['stats'])==440 and len(p['book'])==20 and len(p['details'])==10
assert all(int(z['两项同达'])==0 for z in p['gates'])
import io
f=io.StringIO(newline='');w=csv.writer(f)
w.writerow('区间 方案 成本 事后检验 开仓 净胜 期末权益 最大回撤百分比 最低权益 同向重叠次数 原止损估值越界次数'.split());w.writerows(p['bounds'])
put('reports/止损及重仓敏感性.csv',f.getvalue().encode('utf-8-sig'))
doc=Path('template.html').read_text('utf8')
assert doc.count('@DATA@')==1
p['monthrisk']=get('30天启动风险')
assert len(p['monthrisk'])==10
doc=doc.replace('@DATA@',json.dumps(p,ensure_ascii=False,separators=(',',':'),allow_nan=False))
put('reports/100倍成交与回踩研究.html',doc)
print('PASS report',len(doc.encode()),sha(doc.encode()))
