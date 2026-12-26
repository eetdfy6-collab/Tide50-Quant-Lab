from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys
base=Path(__file__).resolve().parent
now=1798306995700
def testdata():
    d=dict(last=now,now=now+1500,complete=False,eq=100,realized=0,fees=0,funding=0,cash=100,closed=0,dd=0,wins=0,failures=0,entries=0,issues=0,gaps=0,count=2,signalClose=now-3*60000,start=now-60000,end=now+60000,next=now+61000,curve=[[now-60000,100],[now,100]],positions={},queue={},waiting={},ledger=[],message='',status={'BTCUSDT':'等待信号','ETHUSDT':'等待信号'},quotes={'BTCUSDT':dict(price=49230,trade=49230,source='trades'),'ETHUSDT':dict(price=1500,trade=None)},volume=dict(valid=4,requests=11,limited=7,candidates=4,expired=0))
    d['feed']=dict(version='okx-trade-1',since=now-60000,symbols={'BTCUSDT':dict(needed=7,valid=7,recovered=4,missed=0,last={'at':now,'source':'trades','age':1200},lastError=dict(source='ticker',at=now,why='http429'))})
    return d
with sync_playwright() as w:
 b=w.chromium.launch(headless=True,channel='msedge')
 page=b.new_page(viewport={'width':390,'height':800},offline=True)
 errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 html=(base/'updated/dashboard.html').read_text('utf8')
 page.route('**/*',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(testdata())) if r.request.url.endswith('/m/data') else r.fulfill(status=200,content_type='text/html; charset=utf-8',body=html))
 page.goto('https://offline.invalid/m')
 page.locator('#feed .item').first.wait_for(timeout=5000)
 feed=page.locator('#feed')
 assert '近期逐笔' in feed.inner_text() and '限流 429' in feed.inner_text() and '100.0%' in feed.inner_text() and '本轮无需查询' in feed.inner_text()
 data=testdata()
 data['message']='BTC 无可用成交价，暂停本轮开仓及该币主动止盈'
 data['quotes']['BTCUSDT']['trade']=None
 data['feed']['symbols']['BTCUSDT'].update(valid=6,missed=1)
 page.evaluate('d=>show(d)',data)
 assert '成交价缺失' in feed.inner_text() and '85.7%' in feed.inner_text() and '查看采样' in page.locator('#status').inner_text()
 for width in (320,375,430,920):
  page.set_viewport_size({'width':width,'height':800})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
 data['failures']=1;page.evaluate('d=>show(d)',data);assert '等待刷新' in feed.inner_text()
 data['failures']=0;del data['feed'];page.evaluate('d=>show(d)',data);assert '等待采样' in feed.inner_text()
 if '--live-copy' in sys.argv:
    data=json.loads((base/'.local/after.json').read_bytes())
    state=data['state'];state.update(now=data['now'],next=data['next'])
    page.evaluate('d=>show(d)',state)
    assert 'NaN' not in feed.inner_text() and 'undefined' not in feed.inner_text()
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':800})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('PASS saved live snapshot rendered in offline phone layout')
 assert not errs,[type(e).__name__ for e in errs]
 print('PASS dashboard 4 widths | fallback, failure, idle, warning and pre-upgrade state')
 b.close()
