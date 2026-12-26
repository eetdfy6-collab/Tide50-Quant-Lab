from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':1200,'height':900},offline=True)
 errors=[]
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.goto((Path(__file__).resolve().parent/'results'/'趋势成交与亏损复核.html').as_uri())
 assert not errors,errors
 assert '86.56' in p.locator('#summary tr.chosen').inner_text()
 result=p.evaluate("""()=>{
 let trials=0,rows=0,charts=0;
 for(const a of Object.values(D.book)){
  state(a.g,a.m,a.n);
  if (current.id!==a.id||document.querySelector('tr.chosen').dataset.n!==a.n||document.querySelector('tr.chosen td:nth-child(2)').textContent!==fmt(a.balance))throw Error('state '+a.id)
  if (found.length!==a.count||Math.abs(found.reduce((s,v)=>s+v[6],0)-a.net)>1e-4)throw Error('trades '+a.id)
  if(/NaN|undefined|\\[object Object\\]/.test(document.querySelector('main').textContent))throw Error('display '+a.id)
  if(D.days[a.id]){charts++;if(Math.abs(D.days[a.id].at(-1)-a.balance)>1e-5||$('chart').width===0)throw Error('curve '+a.id)}
  trials++;rows+=a.count;
 }
 return [trials,rows,charts]
}""")
 p.locator('#extra').click()
 assert p.locator('#g').input_value()=='outside'
 p.locator('#reset').click()
 p.locator('#g').select_option('all')
 p.locator('#n').select_option('C')
 p.locator('#filter').select_option('loss')
 assert '54 笔' in p.locator('#index').inner_text()
 p.locator('#next').click()
 assert '2 / 7' in p.locator('#index').inner_text()
 p.locator('#prev').click()
 p.locator('[data-n="P"]').click()
 p.locator('#m').select_option('double')
 assert '58.82%' in p.locator('#summary tr.chosen').inner_text()
 p.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
 for size in [320,390,720,1280]:
  p.set_viewport_size({'width':size,'height':850})
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),size
  assert not errors,errors
 print('PASS UI',*result,'4 widths, selectors, losses, paging')
 b.close()
