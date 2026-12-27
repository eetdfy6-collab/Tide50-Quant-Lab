from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True)
 for width in [390,1280]:
  p=b.new_page(viewport={'width':width,'height':880});errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('http**://**',lambda r:r.abort())
  p.goto((Path(__file__).parent/'results/四项P0研究看板.html').resolve().as_uri())
  def count(n):
   assert p.locator('#details tbody tr').count()==n
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('#port tbody tr').count()==12
  count(102);p.locator('#only').check();count(17)
  p.locator('#only').uncheck();p.locator('#period').select_option('recent');count(3)
  assert '+76.81' in p.locator('#sub').inner_text()
  p.locator('button[data-v=extra]').click();count(30)
  p.locator('#only').check();count(26)
  p.locator('#period').select_option('check');count(17)
  assert '-67.41' in p.locator('#sub').inner_text()
  p.locator('button[data-v=mom]').click();count(68)
  p.locator('#only').check();count(36)
  p.locator('#ref').select_option('F')
  assert '+0.16' in p.locator('#port').inner_text()
  p.locator('#g').select_option('month');p.locator('#stress').check()
  assert '60.99' in p.locator('#port').inner_text()
  assert not errors,errors
  print('PASS',width,'12 versions / 102 retests / 30 re-entries / 68 reached / stress')
  p.close()
 b.close()
