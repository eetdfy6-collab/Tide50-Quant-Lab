from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True)
 for width in (390,1280):
  p=b.new_page(viewport={'width':width,'height':844});errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('http**://**',lambda r:r.abort())
  p.goto((Path('flow')/'量价与逐笔成交.html').resolve().as_uri())
  assert p.locator('#data table tbody tr').count()==31
  assert p.locator('svg rect').count()==23
  assert '−77.09' in p.locator('header').inner_text()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('nav a').count()==6
  p.locator("a[href='#data']").click()
  assert p.url.endswith('#data') and not errors
  print('PASS UI',width);p.close()
 b.close()
