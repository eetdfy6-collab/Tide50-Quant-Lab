from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':1180,'height':900},offline=True)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(Path('results/真假回踩研究.html').resolve().as_uri())
 assert not errors,errors
 assert '亏 8.20 U' in p.locator('header').inner_text()
 assert '-8.20' in p.locator('tr.chosen').inner_text()
 print(p.evaluate("""()=>{
 let count=0;
 for(let g in D.sections)for(let cost of ['','2'])for(let n in D.rules){
  $('group').value=g;$('cost').value=cost;$('model').value=n;render();
  const a=get(g,n+cost);
  if($('models').querySelector('.chosen td:nth-child(2)').textContent!==String(a.r)||$('periods').querySelectorAll('tbody tr').length!==a.runs)throw Error(g+n)
  if(/undefined|NaN|\\[object Object\\]/.test(document.querySelector('main').textContent))throw Error('bad values')
  count++;
 }
 for(idx=0;idx<all.length;idx++){reveal=true;draw();if(!$('result').textContent.includes('原单')||!$('picture').querySelector('svg'))throw Error('detail');reveal=false;draw();if($('picture').querySelectorAll('g').length!==6||$('result').textContent.includes('原单'))throw Error('future')}
 idx=0;reveal=true;draw();return 'PASS UI '+count+' settings '+all.length+' open and blind charts'
}"""))
 p.locator('#resultType').select_option('pass')
 assert p.locator('#choice option').count()==40
 p.locator('#next').click()
 assert '2 / 40' in p.locator('#chartTitle').inner_text()
 p.locator('#toggle').click()
 assert '已隐藏' in p.locator('#picture').inner_text() or '已隐藏' in p.locator('#picture').text_content()
 p.locator('#group').select_option('check');p.locator('#cost').select_option('');p.locator('#model').select_option('Y')
 assert '53.11' in p.locator('tr.chosen').inner_text()
 p.evaluate("document.querySelectorAll('details').forEach(x=>x.open=true)")
 for size in [320,390,720,1280]:
  p.set_viewport_size({'width':size,'height':850})
  p.evaluate('draw()')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),size
 assert not errors,errors
 print('PASS filters, reveal, paging and 4 screen widths')
 b.close()
