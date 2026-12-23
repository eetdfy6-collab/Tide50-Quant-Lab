from pathlib import Path
import zipfile,csv,json
from html.parser import HTMLParser
p=Path(__file__).resolve().parent
out=p/'outputs'
class Check(HTMLParser):
 def __init__(self):
  super().__init__();self.stack=[];self.num=0
 def handle_starttag(self,tag,attrs):
  if tag not in ('meta','br','hr','link','input'):self.stack.append(tag)
  if tag=='table':self.num+=1
 def handle_endtag(self,tag):
  v=self.stack.pop();assert v==tag,(v,tag)
doc=Check()
s=(out/'戊辰_反弹做空和动态止盈.html').read_text(encoding='utf8')
doc.feed(s);assert not doc.stack and doc.num==5
assert all(k in s for k in ['95.94','226.77','97.53','77.66%','-1.24','8 笔','55.14%'])
assert 'None' not in s and 'NaN' not in s
for f in out.glob('*.csv'):
 with f.open(encoding='utf-8-sig') as j:rows=list(csv.reader(j));assert all(len(v)==len(rows[0]) for v in rows)
 print(f.name,len(rows)-1)
data=json.loads(Path('exit.json').read_text())
prev=json.loads(Path('transfer/output.json').read_text())
for x,y in zip(data[:16],prev):assert x['trades']==y['trades']
for x in data:
 assert abs(x['cash']-100-sum(t['net'] for t in x['trades']))<1e-6
 assert x['w']==sum(t['net']>0 for t in x['trades'])
 assert all(t['net']>=4 for t in x['trades'] if t['why'] in ['TP','EARLY'])
 assert all(t['end']>=t['start']>t['bar'] for t in x['trades'])
with (out/'两币模拟逐笔.csv').open('w',newline='',encoding='utf-8-sig') as j:
 import datetime
 def dt(t):return datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
 w=csv.writer(j);w.writerow('反弹等待|回吐退出|费用倍数|时段|触发信号|开仓|退出|合约|方向|含滑点开价|含滑点平价|名义U|保证金U|手续费U|已含滑点U|净资金费U|净额U|原因'.split('|'))
 for a in data:
  for t in a['trades']:
   w.writerow([a['config']['rebound'],a['config']['early'],a['config']['cost'],a['period'],dt(t['bar']),dt(t['start']),dt(t['end']),t['s'],'多' if t['side']==1 else '空',t['entry'],t['exit'],t['notional'],t['margin'],t['fees'],t['slip'],t['fund'],t['net'],t['why']])
txt="""# 戊辰第二次复核
打开 outputs/戊辰_反弹做空和动态止盈.html 可阅读全文。BTC 空单分组和逐份路径是录屏中的手工计划，按独立计划和单一账户两种口径计算。第一组固定中点且 12 小时持仓的参照会在不同的管理场景下重复出现。管理消息逐笔对照为独立样本，不能视为同一账户。管理说明中部分手工例算未计资金费，实际对照表已计。两币移植实验、两币模拟逐笔和两币首月压力为我们自己的信号。方案、补充检验与 transfer/方案.md 解释规则。模拟不含私有账户、密钥或真实资金。
## 复算
在解压目录使用 Python 3.11 和支持 findLast 的 Node.js。先运行下列四条命令，所有数据随包，离线即可运行。
node transfer/skip.mjs wave100
node transfer/rebound.mjs wave100
node extend.mjs wave100
python -B report.py
脚本会更新解压目录内的输出。若仅复算老师原始计划，在报告脚本之前运行 python -B replay.py 即可查看分组结果。录屏原始资料留在本人电脑，包内仅保留提取出的点位、管理摘要与复算资料。
两币逐笔中的 all 是全程连续，before 为7月1日至10月28日前，during 为10月28日至11月28日前，after 为11月28日至12月23日10点前。时间均为2026年北京时间。各段分别重置，重叠测试不得相加。EARLY 是触及 1.5R 后回吐退出，TP 是满足 2R 及净4 U 止盈，SL 是止损，MOVE 是移动止损，TOUCH 表示分钟内触及，TIME 为持有到期，END 为期末结算，STRESS 为压力线退出。"""
pack=out/'戊辰_复算和数据.zip'
with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in ['analysis.py','replay.py','shufflecheck.py','report.py','extend.mjs','方案.md','补充检验.md','auditnote/message.md','transfer/方案.md','transfer/skip.mjs','transfer/rebound.mjs','transfer/rules.mjs','transfer/反弹做空迁移核验.md','transfer/等待明细.csv','transfer/三组交易.csv','transfer/三组复核.csv']:z.write(f)
 for a in ['first','second','third','source','outputs']:
  for f in Path(a).iterdir():
   if f.suffix in ('.tsv','.md','.csv','.html','.json'):z.write(f)
 wv=p.parent/'new-chat-2/wave100'
 for f in wv.rglob('*.json'):z.write(f,'wave100/'+f.relative_to(wv).as_posix())
 z.writestr('阅读说明.md',txt)
with zipfile.ZipFile(pack) as z:assert z.testzip() is None
print('OK',pack.stat().st_size)
