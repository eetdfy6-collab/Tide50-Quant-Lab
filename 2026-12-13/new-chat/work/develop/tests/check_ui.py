"""Optional developer smoke test. Uses a temporary paper account and local installed Chromium."""
from pathlib import Path
import tempfile,sys,threading,os,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import *
from playwright.sync_api import sync_playwright

def smoke():
    with tempfile.TemporaryDirectory() as root, sync_playwright() as p:
        eng=Engine(Client(),DEFAULTS,Path(root))
        bt=replay(read(HISTORY),DEFAULTS)
        eng.tick()
        server,url=dashboard(eng,bt)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(channel="chrome",headless=True)
        page=browser.new_page(viewport={'width':1400,'height':1030})
        page.set_default_timeout(7000)
        errs=[]
        page.on("pageerror",lambda e:errs.append(str(e)))
        page.on("dialog",lambda d:d.accept())
        page.goto(url)
        page.locator('#quotes .coin').first.wait_for()
        assert page.locator('#quotes .coin').count()==5
        page.screenshot(path='../home.png',full_page=True)
        page.click('#history')
        page.locator('#btcurve svg').wait_for()
        page.screenshot(path='../history.png')
        with page.expect_download() as d:
            page.click('#csv')
        assert len(d.value.path().read_bytes())>5000
        page.click('#now')
        page.click('#pause')
        page.locator('#pause',has_text='恢复开仓').wait_for()
        assert eng.st['paused']
        page.click('#pause')
        page.locator('#pause',has_text='暂停开仓').wait_for()
        assert not eng.st['paused']
        page.click('#logs')
        assert page.locator('#events div').count()==2
        page.set_viewport_size({'width':390,'height':844})
        page.wait_for_timeout(120)
        page.screenshot(path='../phone.png')
        assert page.evaluate('document.documentElement.scrollWidth')<=390
        page.click('#quit')
        assert eng.stop.wait(2)
        browser.close()
        server.shutdown()
        server.server_close()
        assert not errs,errs
        print('Dashboard tests passed.')
if __name__=='__main__': smoke()
