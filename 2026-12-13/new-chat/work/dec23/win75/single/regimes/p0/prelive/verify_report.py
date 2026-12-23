from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as engine:
 browser=engine.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
 page=browser.new_page(viewport={'width':390,'height':844},offline=True)
 page.goto(Path('100U首月风险复核.html').resolve().as_uri())
 for width in [390,1280]:
  page.set_viewport_size({"width":width,"height":820})
  assert page.evaluate("document.body.scrollWidth<=window.innerWidth")
  assert page.locator('svg polyline').count()==3
  assert page.locator('svg circle').count()==252
  assert page.locator('tbody tr').count()==31
  assert all(x in page.locator("body").inner_text() for x in ['0.0574','69.55','62.31','50.28%','739.88','4.81','52.55%','86.92'])
  print('mobile or desktop verified',width)
 browser.close()