from common import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 browser=w.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1250,'height':950},offline=True)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path('reports/四项P0研究.html').resolve().as_uri())
 assert not errors,errors
 assert '757.44 U' in page.locator('#cards').inner_text()
 for name,count in [('gates',14),('combined',14),('stage',4),('stops',20),('delta',8),('trails',7),('pairs',12),('rolling',16),('quarter',8),('top',3),('monthly',24)]:
  assert page.locator('#'+name+' tbody tr').count()==count,name
 n=page.evaluate("""()=>{
 let n=0;
 for(const g of ['all','dev','new'])for(const mode of ['base','double','strict','late','clip','noBTC'])for(const v of ns){
  $('g').value=g;$('n').value=v;$('m').value=mode;show();
  if($('matrix').querySelectorAll('tbody tr').length!==14||$('cards').querySelector('b').textContent!==$('matrix').querySelector('tr.sel td:nth-child(2)').textContent+' U'||a.id!==v)throw Error('table');
  if(/NaN|undefined|@DRAW@|@DATA@/.test(document.querySelector('main').textContent))throw Error('missing');
  if(a.curve.length!==b.curve.length||Math.abs(a.curve.at(-1)-a.end)>.0001)throw Error('curve');
  n++;
 }return n;
}""")
 assert n==252
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#g','new');page.select_option('#n','EBR');page.select_option('#m','base')
 assert '128.93 U' in page.locator('#cards').inner_text()
 page.locator('#day').focus();page.keyboard.press('Home')
 assert '起点' in page.locator('#point').inner_text()
 page.locator('[data-n="C"]').click()
 assert '155.55 U' in page.locator('#cards').inner_text()
 assert page.locator('#curve').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>500')
 page.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
 for width in (320,390,720,1250):
  page.set_viewport_size({'width':width,'height':844})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
 print('PASS HTML',n,'states, 20 stops, 7 trails, 12 pairs, 24 months, 4 widths, controls, chart')
 browser.close()
