from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as b:
 browser=b.chromium.launch(channel='msedge',headless=True)
 for w in [390,1320]:
  p=browser.new_page(viewport={'width':w,'height':880});errors=[]
  p.on('pageerror',lambda error:errors.append(str(error)))
  p.goto((Path(__file__).parent/'results'/'回踩与反手研究.html').resolve().as_uri())
  assert p.locator('#bars button').count()==23 and '89.97' in p.locator('#kpi').inner_text(),errors
  assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
  p.locator('#reb').check()
  assert '97.07' in p.locator('#kpi').inner_text()
  p.locator('#reb').uncheck()
  p.locator('#stress').check()
  assert '74.33' in p.locator('#kpi').inner_text()
  p.locator('#stress').uncheck()
  p.locator('#rule').select_option('A')
  assert '72.74' in p.locator('#kpi').inner_text()
  p.locator('#bars button').nth(9).click();assert '2025-10' in p.locator('#readout').inner_text()
  p.locator('summary').nth(1).click();p.locator('#status').select_option(label='模拟成交')
  assert p.locator('#fills tbody tr').count()==19 and not errors,errors
  print('PASS',w,'monthly controls / chart / 19 matched trades')
  p.close()
 browser.close()
