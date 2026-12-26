from common import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 browser=w.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1280,'height':960},offline=True)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path('reports/100倍成交与回踩研究.html').resolve().as_uri())
 assert not errors,errors
 assert '279.52 U' in page.locator('#cards').inner_text()
 assert page.locator('#gates tbody tr').count()==16 and page.locator('#detail tbody tr').count()==10
 assert page.locator('#bounds tbody tr').count()==8
 n=page.evaluate("""()=>{
 let n=0;
 for(const g of ['joined','hold','fresh','isolated','continuous'])for(const c of Object.keys(modes))for(const m of nms){
  $('g').value=g;$('n').value=m;$('c').value=c;show();
  if($('matrix').querySelectorAll('tbody tr').length!==16||$('cards').querySelector('b').textContent!==$('matrix').querySelector('tr.sel td:nth-child(2)').textContent+' U'||a.id!==m)throw Error('table');
  if(/NaN|undefined/.test(document.querySelector('main').textContent))throw Error('missing');
  n++;
 }return n;
}""")
 assert n==560
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#g','hold');page.select_option('#n','PW');page.select_option('#c','base')
 assert '63.23 U' in page.locator('#cards').inner_text()
 page.locator('#day').focus();page.keyboard.press('Home')
 assert '起点' in page.locator('#point').inner_text()
 page.locator('[data-id="A"]').click()
 assert '113.02 U' in page.locator('#cards').inner_text()
 assert page.locator('#curve').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>500')
 page.locator('summary').last.click()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
 print('PASS HTML',n,'combinations, 10 hold trades, mobile, controls, chart')
 browser.close()
