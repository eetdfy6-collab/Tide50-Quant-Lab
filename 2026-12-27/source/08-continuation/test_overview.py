from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 for width in [390,1280]:
  pg=b.new_page(viewport={'width':width,'height':930})
  errors=[]
  pg.on('pageerror',lambda err:errors.append(str(err)))
  pg.route('http**://**',lambda r:r.abort())
  pg.goto((Path(__file__).parent/'results/快速突破研究总览.html').resolve().as_uri())
  assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
  def test(selector,count):
   assert pg.locator('#'+selector+' tbody tr').count()==count
  test('orders',145);test('extra',18);test('compare',9)
  assert '-66.85' in pg.locator('#tiles').inner_text()
  pg.locator('#kind').select_option('breakout');test('extra',9)
  assert '-46.78' in pg.locator('#tiles').inner_text()
  pg.locator('#yr').select_option('dev');test('extra',7)
  pg.locator('#status').select_option('stop');test('orders',63)
  pg.locator('#fy').select_option('check');test('orders',34)
  pg.locator('#status').select_option('reach');test('orders',37)
  assert '+117.46' in pg.locator('#detailcount').inner_text()
  pg.locator('#stress').check()
  assert '78.71' in pg.locator('#compare').inner_text()
  pg.locator('#group').select_option('month')
  assert '60.99' in pg.locator('#compare').inner_text()
  test('branches',4)
  assert '94.70' in pg.locator('#branches').inner_text()
  pg.locator('#bg').select_option('recent')
  assert '123.74' in pg.locator('#branches').inner_text()
  pg.locator('#bs').check()
  assert '96.00' in pg.locator('#branches').inner_text()
  assert not errors,errors
  print('PASS',width,'filters + 12 strategies + stress + 145 trades')
  pg.close()
 b.close()
