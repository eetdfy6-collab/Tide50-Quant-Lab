from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 for width in [390,1280]:
  pg=b.new_page(viewport={'width':width,'height':930})
  errors=[]
  pg.on('pageerror',lambda err:errors.append(str(err)))
  pg.goto((Path(__file__).parent/'results/快速突破逐笔复核.html').resolve().as_uri())
  assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert pg.locator('#orders tbody tr').count()==145
  for s,num,val in [('drop',141,'-57.60'),('common',116,'-30.27'),('limited',136,'-49.50'),('four',4,'+78.38')]:
   pg.locator('[data-v='+s+']').click()
   assert pg.locator('#orders tbody tr').count()==num and val in pg.locator('#lines').inner_text(),s
  pg.locator('[data-v=all]').click()
  pg.locator('#year').select_option('check')
  assert pg.locator('#orders tbody tr').count()==78 and '-67.87' in pg.locator('#stats').inner_text()
  pg.locator('#reason').select_option(label='移动保护')
  assert pg.locator('#orders tbody tr').count()==22
  pg.locator('#stress').check()
  assert pg.locator('#compare tbody tr').count()==7 and '78.71' in pg.locator('#compare').inner_text()
  assert not errors,errors
  print('PASS',width,'filters + stress + 145 trades')
  pg.close()
 b.close()
