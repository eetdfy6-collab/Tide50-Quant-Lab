from pathlib import Path
import json,csv,statistics as st,sys
p=Path(__file__).resolve().parent
data=[json.loads((p/(k+'.json')).read_bytes()) for k in ['y23','y24','month']]
rows=[r for z in data for r in z['accounts']];trades=[r for z in data for r in z['trades']]
assert len(rows)==len(set(a['id']for a in rows))==184
for i in rows:
 t=[z for z in trades if z['id']==i['id']]
 assert len(t)==i['count'] and i['win']==sum(z['net']>0 for z in t)
 assert abs(i['eq']-50-sum(z['net']for z in t))<1e-7
 if t:assert abs(min(t,key=lambda z:(z['entry'],z['seq']))['eq']-50)<1e-7
 for a in t:
  assert a['margin']<=.05*a['eq']+1e-7 and abs(100*a['margin']-abs(a['q'])*a['entryPrice'])<1e-6
  assert abs(a['goal']-max(4,.8*a['margin']))<1e-7
  assert abs(a['net']-(a['exitPrice']-a['entryPrice'])*a['q']+a['fee']-a['fund'])<1e-7
  assert abs(a['fee']-abs(a['q'])*(a['entryPrice']+a['exitPrice'])*(.001 if i['n'].endswith('2')else .0005))<1e-6
  assert i['start']<=a['entry']<a['exit']<=i['end']
  if a['why']=='主动止盈':assert a['net']>=a['goal']-1e-7
def summary(tab):
 a=sorted(r['net']for r in tab);q=st.quantiles(a,n=4,method='inclusive')
 print(len(a),st.mean(a),q,min(a),max(a),sum(x>0 for x in a),sum(x<0 for x in a),sum(x>=5 for x in a),sum(x>=10 for x in a),sum(x<=-5 for x in a),st.mean(a[:-5]),'wins/trades',sum(x['win']for x in tab),sum(x['count'] for x in tab))
v=[i for i in rows if i['n']=='LGguard' and i['g']=='month']
summary(v);summary(v[-23:]);summary(v[-12:]);summary([i for i in rows if i['n']=='LGguard2'and i['g']=='month'])
print('last30',[(i['start'],i['end'],i['net'],i['low'])for i in rows if i['n']=='LGguard'and i['g']=='last30'])
out=Path(sys.argv[1])/'outputs';out.mkdir(exist_ok=True)
target=out/'50U独立月度模拟-LGguard.csv'
with target.open('w',encoding='utf-8-sig',newline='')as h:
 c=csv.writer(h);c.writerow(['区间（北京时间）','开始（含）','结束（不含）','月初本金U','开仓笔数','净赢笔数','月净盈亏U','期末权益U','月收益率%','月内最低权益U','月内最大回撤%','手续费U','估算滑点U','资金费收支U','双倍成本净盈亏U','双倍成本期末权益U'])
 for r in [i for i in rows if i['n']=='LGguard']:
  a=next(i for i in rows if i['id']==r['id']+'2')
  c.writerow([r['start'][:7]if r['g']=='month'else '另算30天（未计入月度统计）',r['start'],r['end'],50,r['count'],r['win'],*[round(v,4)for v in [r['net'],r['eq'],2*r['net'],r['low'],r['dd'],r['fee'],r['slip'],r['fund'],a['net'],a['eq']]]])
assert len(list(csv.reader(target.open(encoding='utf-8-sig'))))==47
print(target)
