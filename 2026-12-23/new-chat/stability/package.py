from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import csv
from playwright.sync_api import sync_playwright
p=Path.cwd()
target=p.parent/'outputs'/'稳定性复核'
report=target/'100U盈利稳定性.html'
with sync_playwright() as app:
 browser=app.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
 page=browser.new_page(offline=True)
 page.goto(report.as_uri())
 for width in [390,1280]:
  page.set_viewport_size({"width":width,"height":820})
  assert page.evaluate("document.body.scrollWidth<=window.innerWidth")
  assert page.locator("table").count()==7
  assert page.locator("tbody tr").count()==46

  body=page.locator("body").inner_text()
  assert all(k in body for k in ["36.94","47.65%","30.57","35.76","10,512","14.15"])
  print('layout OK',width)
 browser.close()
files=[report]
for name,expected in [('各期明细',504),('滚动窗口',10512),('交易记录',33331),('只改超时退出',62)]:
 f=target/(name+'.csv')
 with f.open(encoding='utf-8-sig') as handle:assert sum(1 for x in csv.reader(handle))==1+expected
 files.append(f)
pack=target/'盈利稳定性复算.zip'
readme="""# 100 U 合并账户盈利稳定性
先读结果目录下的网页。表中盈亏均为净额，所有账户均为历史离线模拟。不同仓位、版本、场景、窗口反复使用相同的行情，切勿加总。表格中 SL 是止损、MOVE 是移动保护、TOUCH 为分钟内触线，TP 为主动止盈、TURN 为反转、TIME 为到期、END 为样本结束。
## 本地复算
从压缩包根目录依次执行以下命令。使用支持 findLast 的 Node.js 与 Python 3.10 及以上，不使用账户 API 或网络。
node run.mjs fixed
node run.mjs dynamic
node isolate.mjs
node conditional.mjs fixed
node conditional.mjs dynamic
python -B report.py
最后一条独立核账，输出到解压目录上级的 outputs/稳定性复核，覆盖同名输出。方案.md 定义最初的对照。isolate.mjs 固定原先12小时到期的交易逐笔延长，非可执行的组合回放。conditional.mjs 是事后探索，到期时只有已经启动移动保护且小时趋势同向的持仓才允许继续，最多48小时。
7月数据在 marks 及 tape，8月在 aug，后续数据在 inputs 和 prior。归档附清洗后的公开数据，没有重复打包上游下载目录与下载工具。公开数据来源、格式和校验过程参见两份核验说明。"""
with ZipFile(pack,'w',ZIP_DEFLATED,compresslevel=4) as z:
 for f in files:z.write(f,'结果/'+f.name)
 for f in ['run.mjs','conditional.mjs','isolate.mjs','rules.mjs','report.py','audit.py','方案.md','spec/okx_public.json','tape/来源与核验.md','marks/核验说明.md']:z.write(f)
 for f in Path('aug').glob('*.json'):z.write(f)
 for f in Path('inputs').glob('*.json'):z.write(f)
 for s in ['BTC','BNB','ETH','XRP','SOL']:
  for d in ['marks','prior','tape']:z.write(d+'/'+s+'.json')
 z.writestr('阅读说明.md',readme)
with ZipFile(pack) as z:assert z.testzip() is None
print('archive OK',pack.stat().st_size,[(f.name,f.stat().st_size) for f in files])