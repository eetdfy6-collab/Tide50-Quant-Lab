from prep import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 browser=w.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1200,'height':900},offline=True)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(Path('reports/二次试探研究.html').resolve().as_uri())
 assert not errors,errors
 assert '120.70 U' in page.locator('#cards').inner_text()
 assert page.locator('#gates tbody tr').count()==13 and page.locator('#trades tbody tr').count()==42
 assert page.locator('#stops tbody tr').count()==3
 n=page.evaluate("""()=>{
 let n=0;
 const set=(id,val)=>{document.getElementById(id).value=val};
 for(const g of p.periods)for(const c of p.costs)for(const m of names){
  set('period',g);set('cost',c);set('model',m);show();
  if($('matrix').querySelectorAll('tbody tr').length!==13||$('cards').querySelector('b').innerText!==$('matrix').querySelector('tr.chosen td:nth-child(2)').innerText+' U'||cur.id!==m||$('months').querySelectorAll('tbody tr').length!==(p.costs.indexOf(c)<2?(g==='continuous'?13:2):0))throw Error('table');
  if(/NaN|undefined/.test(document.querySelector('main').textContent))throw Error('missing');
  n++;
 }return n;
}""")
 assert n==195
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#period','fresh');page.select_option('#model','LV');page.select_option('#cost','5_6_1')
 assert '89.40 U' in page.locator('#cards').inner_text()
 page.locator('#day').focus();page.keyboard.press('Home')
 assert '期初' in page.locator('#point').inner_text()
 page.locator('[data-model="L"]').click()
 assert '92.82 U' in page.locator('#cards').inner_text()
 assert page.locator('#plot').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>500')
 page.locator('summary').click()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
 print('PASS offline HTML',n,'states, 42 trades, mobile width 390, controls and canvas')
 browser.close()
