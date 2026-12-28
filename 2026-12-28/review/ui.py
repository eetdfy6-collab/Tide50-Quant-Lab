from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parent
with sync_playwright() as w:
 browser=w.chromium.launch(channel='msedge',headless=True)
 for width in (390,1280):
  a=browser.new_page(viewport={'width':width,'height':818});errors=[]
  a.on('pageerror',lambda e:errors.append(str(e)));a.route('http**://**',lambda r:r.abort())
  a.goto(next(p.glob('50U*.html')).as_uri())
  assert a.locator('#rule option').count()==25 and '3.91' in a.locator('#cards').inner_text()
  for k in ['guard','triple','confirm','impulse','trail']:
   for i in ['1','2']:
    a.select_option('#rule',k);a.select_option('#fee',i)
    assert a.locator('#each tbody tr').count()==45
    assert a.locator('#rank tbody tr').count()==25
    assert a.locator('#heat .box').count()==45
    assert a.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert not errors and a.locator('#walk details tbody tr').count()==23
  assert a.locator('#risk tr').count()==6
  assert a.evaluate('stats.every(z=>accounts.filter(r=>r.cost===z.cost&&r.code===z.code&&r.month>="2023").length===45)')
  print('PASS',width);a.close()
 browser.close()
