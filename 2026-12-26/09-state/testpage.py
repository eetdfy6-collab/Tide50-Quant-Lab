from common import *
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':1180,'height':950},offline=True)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(Path('results/行情识别复核.html').resolve().as_uri())
 assert not errors,errors
 assert '85.48 U' in p.locator('#cards').inner_text()
 for k,n in [('matrix',10),('groups',4),('sevenList',7),('monthsTab',11),('ranks',6),('random',6),('allMatch',12),('book',12)]:
  assert p.locator('#'+k+' tbody tr').count()==n,k
 t=p.evaluate("""()=>{
 let i=0,rows=0;
 for(const g of gs)for(const n of ns){
  for(const m of ['base','double','late']){
   $('g').value=g;$('m').value=m;$('n').value=n;show();
   const v=get(g,n,m);
   if($('cards').querySelector('b').textContent!==fmt(v.balance)+' U'||$('matrix').querySelector('tr.sel td:nth-child(2)').textContent!==fmt(v.balance)||a.id!==n)throw Error('table');
   if(/NaN|undefined|@DRAW@|@DATA@/.test(document.querySelector('main').textContent))throw Error('missing');
   if(a.curve.length!==b.curve.length||Math.abs(a.curve.at(-1)-get(g,n).balance)>.0001)throw Error('curve');
   i++;
  }
  $('bookN').value=n;$('bookG').value=g;page=0;books();
  if(+$('num').textContent.split(' ')[1]!==+get(g,n).count)throw Error('trade count');
  const set=d.history.filter(v=>v[0]===d.labels[g]&&v[1]===n);
  if(Math.abs(set.reduce((s,v)=>s+v[22],0)-get(g,n).net)>.00001)throw Error('trade sum');
  rows+=set.length;
 }
 return [i,rows];
}""")
 assert t==[270,5176],t
 p.set_viewport_size({'width':390,'height':844})
 p.select_option('#g','new');p.select_option('#n','B');p.select_option('#m','base')
 assert '122.89 U' in p.locator('#cards').inner_text()
 p.locator('#day').focus();p.keyboard.press('Home');assert '起点' in p.locator('#point').inner_text()
 p.locator('[data-n="EB"]').click();assert '100.00 U' in p.locator('#cards').inner_text()
 assert p.locator('#curve').evaluate('e=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.filter(x=>x>0).length>200')
 p.select_option('#bookG','check');p.select_option('#bookN','ER');p.select_option('#pick','range')
 assert '32 笔' in p.locator('#num').inner_text()
 p.locator('#next').click();assert '2 / 3' in p.locator('#num').inner_text()
 p.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
 for size in (320,390,720,1250):
  p.set_viewport_size({'width':size,'height':850})
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,(size,errors)
 print('PASS HTML 270 settings, 5176 trades, 90 ledgers, 4 widths, filters, chart')
 b.close()
