from common import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':1280,'height':910},offline=True)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(Path('results/订单流与持仓量复核.html').resolve().as_uri())
 assert not errors,errors
 assert '241.44 U' in p.locator('#cards').inner_text()
 for k,n in [('matrix',13),('gates',2),('roll',5),('recent',7),('ois',5),('depth',4),('fees',4),('sweepTable',3),('coverage',12)]:
  assert p.locator('#'+k+' tbody tr').count()==n,k
 t=p.evaluate("""()=>{
 let i=0,rows=0;
 for(const z of all){
  reset(z.p,z.g,z.m,z.n);
  if($('cards').querySelector('b').textContent!==fmt(z.balance)+' U'||$('matrix').querySelector('tr.sel td:nth-child(2)').textContent!==fmt(z.balance)||a.id!==z.n)throw Error('table '+z.key);
  if(/NaN|undefined|@DRAW@|@DATA@/.test(document.querySelector('main').textContent))throw Error('missing '+z.key);
  if(a.curve.length!==b.curve.length||Math.abs(a.curve.at(-1)-get(z.p,z.g,z.n).balance)>.0001)throw Error('curve '+z.key);
  if(z.m==='base'){
   let list=d.orders.filter(r=>r[0]===z.p&&r[1]===d.periods[z.g]&&r[2]===z.n);
   if(list.length!==+z.count||Math.abs(list.reduce((s,v)=>s+v[24],0)-z.net)>.00001)throw Error('ledger '+z.key);
   rows+=list.length
  }
  i++
 }
 return [i,rows]
}""")
 assert t==[677,4740],t
 p.set_viewport_size({'width':390,'height':844})
 p.locator('#last').click()
 assert '122.82 U' in p.locator('#cards').inner_text()
 p.locator('#day').focus();p.keyboard.press('Home');assert '起点' in p.locator('#point').inner_text()
 p.locator('#main').click()
 assert '99.35 U' in p.locator('#cards').inner_text()
 p.locator('[data-n="EB"]').click();assert '243.45 U' in p.locator('#cards').inner_text()
 assert p.locator('#curve').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>200')
 p.locator('#next').click();assert '2 / 2' in p.locator('#idx').inner_text()
 p.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
 for size in (320,390,720,1250):
  p.set_viewport_size({'width':size,'height':850})
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,(size,errors)
 print('PASS HTML 677 settings, 4740 trades, 4 widths, chart, paging')
 b.close()
