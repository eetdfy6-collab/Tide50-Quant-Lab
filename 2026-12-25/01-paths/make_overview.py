from pathlib import Path
import os,json,csv,collections,hashlib,sys
from datetime import datetime
os.chdir(Path(__file__).resolve().parent)
def items(n):
 with open(n,newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
a=items('continuous.csv')
trade=items('continuous-ledger.csv')
def num(f):return round(float(f),7) if f else None
d=collections.defaultdict(list)
for r in trade:
 dt=(datetime.fromisoformat(r['exit'])-datetime(2026,6,1)).total_seconds()/60
 d[r['run']].append([int(dt),round(float(r['end_cash']),5)])
data={}
for r in a:
 p=d[r['run']]
 assert p==sorted(p,key=lambda v:v[0]) and len(p)==int(r['closed'])
 data[r['run']]={'n':int(r['closed']),'wr':num(r['win_pct']),'eq':num(r['end0']),'r60':num(r['end60']),'r65':num(r['end65']),'low':num(r['lowest']),'dd':num(r['dd_pct']),'cut':r['breach'],'denied':r['first_denied'],'streak':int(r['max_losing_run']),'ntp':int(r['TP_count']),'p':p}
 if not r['breach']:assert abs(float(r['end0'])-p[-1][1])<.00001
assert len(data)==90
base=Path('潮汐研究报告.html').read_text(encoding='utf8')
section=Path('continuous-section.txt').read_text(encoding='utf8').replace('@@MORE@@',json.dumps(data,separators=(',',':'),ensure_ascii=False)).replace('收盘结算 ','已平仓 ')
doc=base.replace('<nav>','<nav><a href="#continuous">6 月至 12 月不补钱</a>').replace('<section id="first">',section+'\n<section id="first">')
doc=doc.replace('主样本至 12 月 23 日 10:00，另有 35 小时新行情','连续补充检验至 12 月 24 日 21:00，原主样本至 12 月 23 日 10:00')
doc=doc.replace('首月图额外覆盖','首月图及连续补充检验额外覆盖')
doc=doc.replace('利息和返还分别核算','资金费和手续费返还分别核算')
doc=doc.replace('原信号直接入场</option>','原信号直接入场</option>')
assert doc.count('id="continuous"')==1 and '@@MORE@@' not in doc
dst=Path('00-波段策略研究全览.html')
if '--save' in sys.argv and not dst.exists():dst.write_bytes(doc.encode('utf8'))
b=dst.read_bytes()
assert b==doc.encode('utf8')
print('PASS overview',len(b),len(data),len(trade),hashlib.sha256(b).hexdigest())
