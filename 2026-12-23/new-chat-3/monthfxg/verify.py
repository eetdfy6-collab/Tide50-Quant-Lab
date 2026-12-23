import csv,json,datetime
from pathlib import Path
p=Path(__file__).resolve().parent
def stamp(t):
 return datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
rows=json.loads((p/'monthly.json').read_text(encoding="utf8"))
def write(n,head,lines):
 with (p/(n+'.csv')).open('w',encoding='utf-8-sig',newline='') as file:
  c=csv.writer(file);c.writerow(head.split('|'));c.writerows(lines)
sums=[];detail=[]
for r in rows:
 s=r['summary'];a=[s['name'],'每笔权益5%' if s['percent'] else '每笔5U',s['cost']]
 sums.append(a+[s[k] for k in ['n','w','loss','cash','pnl','bottom','dd','fees','slip','fund','minMargin','maxMargin','pt','least']])
 assert abs(sum(z['net'] for z in r['trades'])+100-s['cash'])<1e-6
 assert sum(z['net']<0 for z in r['trades'])==s['loss']
 for z in r['trades']:
  assert abs((z['exit']-z['entry'])*z['side']*z['notional']/z['entry']-z['fees']+z['fund']-z['net'])<1e-6
  detail.append(a+[z['s'],'多' if z['side']>0 else '空',stamp(z['start']),stamp(z['end'])]+[z[k] for k in ['equity','margin','notional','contracts','entry','exit','fees','slip','fund','net','why']])
 if s['name']=='等待反弹＋回吐退出' and s['percent'] and s['cost']==1:
  for symbol in ['BTCUSDT','ETHUSDT']:
   sub=[z for z in r['trades'] if z['s']==symbol]
   print(symbol,len(sub),sum(z['net']>0 for z in sub),sum(z['net'] for z in sub))
write('录屏月自研策略汇总','自研版本|保证金规则|费用滑点倍数|平仓笔数|净胜笔数|净亏笔数|期末余额U|净盈亏U|最低权益U|最大回撤小数|手续费U|含在成交价中的滑点U|净收资金费U|最低初始保证金U|最高初始保证金U|主动止盈数|最低主动止盈净额U',sums)
write('录屏月自研策略逐笔','自研版本|保证金规则|费用滑点倍数|合约|方向|开仓北京时间|平仓北京时间|开仓前权益U|初始保证金U|名义U|张数|含滑点开价|含滑点平价|手续费U|含在成交价的滑点U|净收资金费U|净盈亏U|退出类别',detail)
