from common import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 browser=w.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1250,'height':950},offline=True)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path('reports/行情切换研究.html').resolve().as_uri())
 assert not errors,errors
 assert '342.97 U' in page.locator('#cards').inner_text()
 for name,count in [('gates',12),('details',23),('cut',6),('risk',18),('side',4),('months',22)]:
  assert page.locator('#'+name+' tbody tr').count()==count,name
 n=page.evaluate("""()=>{
 let n=0;
 for(const g of ['joined','oos','full'])for(const c of ['base','double','strict','late','clip','noBTC'])for(const m of ns){
  $('g').value=g;$('n').value=m;$('c').value=c;show();
  if($('matrix').querySelectorAll('tbody tr').length!==12||$('cards').querySelector('b').textContent!==$('matrix').querySelector('tr.sel td:nth-child(2)').textContent+' U'||a.id!==m)throw Error('table');
  if(/NaN|undefined/.test(document.querySelector('main').textContent))throw Error('missing');
  n++;
 }return n;
}""")
 assert n==216
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#g','oos');page.select_option('#n','T');page.select_option('#c','base')
 assert '71.71 U' in page.locator('#cards').inner_text()
 page.locator('#day').focus();page.keyboard.press('Home')
 assert '起点' in page.locator('#point').inner_text()
 page.locator('[data-n="C"]').click()
 assert '69.11 U' in page.locator('#cards').inner_text()
 assert page.locator('#curve').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>500')
 page.locator('summary').last.click()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
 print('PASS HTML',n,'states, 23 new trades, 22 monthly points, mobile, controls, chart')
 browser.close()
