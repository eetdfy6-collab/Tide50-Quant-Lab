from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True)
 for width in [390,1280]:
  p=b.new_page(viewport={'width':width,'height':880});errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('http**://**',lambda r:r.abort())
  p.goto((Path(__file__).parent/'results/限价研究看板.html').resolve().as_uri())
  def count(n):
   assert p.locator('#events tbody tr').count()==n
   assert p.locator('#months tbody tr').count()==23
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  count(17);assert '10.88' in p.locator('#cards').inner_text()
  p.locator('#only').check();count(6)
  p.locator('#mode').select_option('J');count(10)
  assert '-16.78' in p.locator('#cards').inner_text()
  p.locator('#only').uncheck();p.locator('#period').select_option('dev');count(9)
  p.locator('#cost').select_option('2');p.locator('#period').select_option('april24');count(0)
  p.locator('#period').select_option('march24');count(1)
  assert not errors,errors
  print('PASS UI',width)
  p.close()
 b.close()
