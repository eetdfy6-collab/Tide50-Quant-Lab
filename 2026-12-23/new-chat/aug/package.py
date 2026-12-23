from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import csv
from playwright.sync_api import sync_playwright
p=Path.cwd()
target=p.parent/'outputs'/'P0第二轮'
report=target/'100U第二轮复核.html'
with sync_playwright() as app:
 browser=app.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
 page=browser.new_page(offline=True)
 page.goto(report.as_uri())
 for width in [390,1280]:
  page.set_viewport_size({"width":width,"height":820})
  assert page.evaluate("document.body.scrollWidth<=window.innerWidth")
  assert page.locator("table").count()==5
  assert page.locator("tbody tr").count()==35
  assert page.locator("svg circle").count()==345
  body=page.locator("body").inner_text()
  assert all(k in body for k in ["56.89","51.63%","11.08%","137","19.06","2,990","14.95%","4.37 U","88.32"])
  print('layout OK',width)
 browser.close()
files=[report]
for name,expected in [('独立窗口',2990),('连续及分月',234),('交易及止盈空间',14546)]:
 f=target/(name+'.csv')
 with f.open(encoding='utf-8-sig') as handle:assert sum(1 for x in csv.reader(handle))==1+expected
 files.append(f)
pack=target/'第二轮行情与复算.zip'
readme="""# 第二轮 100 U 本金风险验证
直接打开结果目录内的 HTML 即可阅读。先按方案和区间筛选表格，同一时间的不同情形会重复，不能将各行结果相加。独立窗口每行从100 U起算，连续及分月里选8月至12月连续才是全程同一本金回放。
## 离线复算
在解压后的根目录运行以下命令。使用支持 Array.findLast 的 Node.js、Python 3.10 或更新版本，无其他依赖。
```
node test.mjs
python -B report.py
```
第一条生成 tests.json，第二条通过 audit.py 逐笔核对，reach.py 计算理想化12小时可达性，report.py 输出到上一级目录的 outputs/P0第二轮。若原结果已存在会覆盖同名输出。代码不含下单功能，读取包内清洗后的公开数据，未打包上游缓存归档和下载器。8月成交数据和费率在 tape，标记价在 marks。9月的分钟数据、10月以后的标记价、5分钟成交量、资金费、仓位档位在 inputs，10月以后的分钟成交数据在 prior，合约规格在 spec。时间均以 UTC 毫秒保存。方案与数据源说明另附。
12小时事后最有利净额只对8月验证与全期普通成本、可观察完整12小时的记录计算，空白代表不适用。退出原因 SL 为初始止损，MOVE 为移动保护，TOUCH 后缀表示分钟内触发，TIME 是12小时到期，TP 为主动止盈，TURN 为小时方向反转，END 为区间结束结算。"""
with ZipFile(pack,'w',ZIP_DEFLATED,compresslevel=4) as z:
 for f in files:z.write(f,'结果/'+f.name)
 for f in ['test.mjs','rules.mjs','report.py','reach.py','audit.py','预先固定的研究方案.md','spec/okx_public.json','tape/来源与核验.md','marks/核验说明.md']:z.write(f)
 for f in Path('inputs').glob('*.json'):z.write(f)
 for s in ['BTC','BNB','ETH','XRP','SOL']:
  for d in ['marks','prior','tape']:z.write(d+'/'+s+'.json')
 z.writestr('阅读说明.md',readme)
with ZipFile(pack) as z:assert z.testzip() is None
print('archive OK',pack.stat().st_size,[(f.name,f.stat().st_size) for f in files])