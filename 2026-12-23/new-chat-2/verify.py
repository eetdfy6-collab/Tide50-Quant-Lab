from pathlib import Path
import zipfile,csv,os
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parent
out=p/'outputs'
page=out/'老师01_交易思路与点位复核.html'
with sync_playwright() as engine:
 browser=engine.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
 tab=browser.new_page(offline=True)
 errors=[]
 tab.on('pageerror',lambda e:errors.append(str(e)))
 tab.goto(page.as_uri())
 for width in [390,1280]:
  tab.set_viewport_size({'width':width,'height':850})
  assert tab.evaluate('document.body.scrollWidth<=window.innerWidth')
  assert tab.locator('#list tbody tr').count()==89
  tab.select_option('#kind','初发');assert tab.locator('#num').inner_text()=='85 条'
  tab.select_option('#symbol','BTC');assert tab.locator('#num').inner_text()=='76 条'
  tab.select_option('#direction','多');assert tab.locator('#num').inner_text()=='44 条'
  tab.fill('#find','C30');assert tab.locator('#num').inner_text()=='1 条'
  assert tab.locator('svg g').count()==14
  tab.reload()
 assert not errors,errors
 browser.close()
with (out/'老师01_点位与行情核对.csv').open(encoding='utf-8-sig') as f:
 rows=list(csv.reader(f));assert len(rows)==90 and all(len(x)==len(rows[0]) for x in rows)
print('OK mobile desktop filters and csv')
pack=out/'老师01_研究与复算.zip'
with zipfile.ZipFile(pack,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for k in ['first','second','third']:
  for f in ['orders.tsv','notes.md']:z.write(p/k/f,k+'/'+f)
 for x in ['analysis.py','teacher.py']:z.write(p/x,x)
 for f in ['BTC.json','ETH.json','BTC-tier.json','ETH-tier.json','okx_public.json']:z.write(p/'source'/f,'source/'+f)
 for f in out.iterdir():
  if f.suffix in ('.html','.csv','.md'):z.write(f,'outputs/'+f.name)
 z.writestr('说明.md','''# 戊辰（老师01）录屏复算
直接用浏览器打开 outputs 下的报告。Python 3.11 在解压后的根目录执行 python -B teacher.py 可以重建页面、表格和消息索引。使用随包的公开行情及文本摘录，无需联网或密钥。没有打包视频、聊天截图、私信或任何账户访问地址。
日期按用户确认的 2026 年北京时间。所有行情分析只使用 BTC 和 ETH。OKX 公开历史分钟成交数据按 UTC 毫秒、开、高、低、收、张数排列，时间从 10 月 1 日零点至 12 月 23 日 10 时前。原始金额表中保留了已撤订单，不能把所有记录当成交易。视频分秒为定位点，可能与对应信息完整显示的时刻相差几帧。记录标识 A、B、C 分别对应前中后三段。100 倍为用户自己的新研究设定，500 U 为名义上限，目标盈亏以整笔单价退出估算，未计入未来资金费或强平。''')
with zipfile.ZipFile(pack) as z:assert z.testzip() is None
print([(a.name,a.stat().st_size) for a in out.iterdir()])
