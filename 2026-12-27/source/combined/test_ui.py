from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True)
 for width in [390,1280]:
  p=b.new_page(viewport={'width':width,'height':850});errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('http**://**',lambda r:r.abort())
  p.goto((Path('results')/'确认代价.html').resolve().as_uri())
  for k,num in [('main',46),('y25',24),('y26',22),('prior',20),('month',23),('dec',2),('new',4)]:
   p.locator('#g').select_option(k)
   for c in ('','2'):
    p.locator('#c').select_option(c)
    assert p.locator('#compare tbody tr').count()==10
    assert p.locator('#parts tbody tr').count()==6
    assert p.locator('#periods tbody tr').count()==num
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  p.locator('#g').select_option('main');p.locator('#n').select_option('Y');p.locator('#c').select_option('')
  assert '94.86' in p.locator('#metrics').inner_text()
  assert not errors,errors
  print('PASS UI',width);p.close()
 b.close()
