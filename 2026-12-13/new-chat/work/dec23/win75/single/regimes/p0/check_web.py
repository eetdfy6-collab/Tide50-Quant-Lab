from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parent
with sync_playwright() as engine:
 browser=engine.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
 page=browser.new_page(viewport={'width':390,'height':844},offline=True)
 errors=[]
 page.on('pageerror',lambda ex:errors.append(str(ex)))
 page.goto((p/'P0入场与止损研究.html').as_uri())
 assert page.locator('#rows tr').count()==10
 assert page.evaluate("document.body.scrollWidth<=390")
 assert '34.55' in page.locator('#cards').inner_text()
 page.locator('button[data-k="DH"]').click(timeout=2500)
 assert '34.03' in page.locator('#cards').inner_text()
 page.select_option('#period','recent')
 assert '-4.71' in page.locator('#cards').inner_text()
 page.select_option('#cap','50')
 assert page.evaluate("document.body.scrollWidth<=390")
 page.set_viewport_size({'width':1300,'height':960})
 for cap in ['100','50']:
  for window in ['history','recent','hold']:
   for cost in ['0','1','2']:
    page.select_option('#period',window);page.select_option('#cap',cap);page.select_option('#scenario',cost)
    assert page.locator('#rows tr').count()==10
    page.locator('button[data-k="K"]').click(timeout=2500)
    assert all(t not in page.locator('main').inner_text() for t in ['NaN','undefined','null'])
 assert not errors,errors
 print('PASS 18 filter combinations, mobile layout and interactive detail')
 browser.close()