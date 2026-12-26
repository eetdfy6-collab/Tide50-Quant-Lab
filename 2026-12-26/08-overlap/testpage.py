from prepare import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 browser=w.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1280,'height':920},offline=True)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path('reports/震荡与双币复核.html').resolve().as_uri())
 assert not errors,errors
 assert '28.82 U' in page.locator('#cards').inner_text()
 for name,count in [('matrix',15),('attr',7),('byMonth',23),('monthly',15),('rolling',9),('risks',4),('costs',15),('new',6),('trades',12)]:
  assert page.locator('#'+name+' tbody tr').count()==count,name
 n=page.evaluate("""()=>{
 let i=0;
 for(const g of ['full','dev','check','dec','gap','new','extend'])for(const m of (g==='extend'?['base']:['base','double','late','strict']))for(const v of names){
  $('g').value=g;$('n').value=v;$('m').value=m;show();
  const x=get(v,g,m);
  if($('matrix').querySelectorAll('tbody tr').length!==15||$('cards').querySelector('b').textContent!==$('matrix').querySelector('tr.sel td:nth-child(2)').textContent+' U'||a.id!==v||$('cards').querySelector('b').textContent!==f(x.end)+' U')throw Error('table');
  if(/NaN|undefined|@DRAW@|@DATA@/.test(document.querySelector('main').textContent))throw Error('missing');
  if(a.curve.length!==b.curve.length||Math.abs(a.curve.at(-1)-get(v).end)>.0001)throw Error('curve');
  i++;
 }
 for(const v of names)for(const p of ['原全期','新增46小时45分']){
  $('ver').value=v;$('period').value=p;$('scope1').value='all';page=0;trades();
  if(+$('index').textContent.split(' ')[1]!==+get(v,p==='原全期'?'full':'new').count)throw Error('trade count');
 }
 return i;
}""")
 assert n==375
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#g','new');page.select_option('#n','W');page.select_option('#m','base')
 assert '107.77 U' in page.locator('#cards').inner_text()
 page.locator('#day').focus();page.keyboard.press('Home')
 assert '起点' in page.locator('#point').inner_text()
 page.locator('[data-n="EB"]').click()
 assert '100.00 U' in page.locator('#cards').inner_text() and '—' in page.locator('#cards').inner_text()
 assert page.locator('#curve').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>500')
 page.select_option('#ver','J');page.select_option('#period','原全期');page.select_option('#scope1','wave')
 assert '253 笔' in page.locator('#index').inner_text()
 page.locator('#next').click()
 assert '2 / 22' in page.locator('#index').inner_text()
 page.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
 for width in (320,390,720,1250):
  page.set_viewport_size({'width':width,'height':844})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
 print('PASS HTML',n,'states, 30 order sets, paging, 4 widths, controls, chart')
 browser.close()
