from prepare import *
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 browser=p.chromium.launch(channel="msedge",headless=True)
 page=browser.new_page(viewport={'width':1200,'height':950},offline=True)
 errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 page.goto(Path('reports/100倍波段研究.html').resolve().as_uri())
 assert not errs,errs
 checks=0
 for g in ('continuous','isolated'):
  page.select_option('#period',g)
  for m in ('base','stress'):
   page.select_option('#cost',m)
   for id in ('A','AP','C','L','H','LP','CP','AS','P','S','U','E'):
    page.select_option('#model',id)
    assert not errs,errs
    assert page.locator('#matrix tbody tr').count()==12 and page.locator('#monthly tbody tr').count()==15
    assert page.locator('#gates tbody tr').count()==12
    assert page.locator('#cards b').first.text_content().split()[0]==page.locator('#matrix tr.sel td').nth(3).text_content()
    assert 'NaN' not in page.locator('main').inner_text()
    checks+=1
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#cost','base');page.select_option('#model','H')
 assert '74.74' in page.locator('#cards').inner_text()
 page.select_option('#period','continuous')
 assert '149.07' in page.locator('#cards').inner_text()
 page.locator('#day').focus();page.keyboard.press('Home')
 assert '期初' in page.locator('#point').inner_text()
 page.locator('#matrix [data-m="L"]').click()
 assert page.locator('#model').input_value()=='L'
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not errs
 assert page.locator('#chart').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>500')
 print('PASS render',checks,'scenarios, scrubber, controls, mobile width, canvas')
 browser.close()
