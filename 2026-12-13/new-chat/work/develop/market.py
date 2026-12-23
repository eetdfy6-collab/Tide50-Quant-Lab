"""Binance USDⓈ-M public data and signed requests. Python 3.10+."""
from __future__ import annotations
import concurrent.futures as futures
from datetime import datetime, timezone
from decimal import Decimal as D, ROUND_DOWN, ROUND_UP
import hashlib, hmac, json, math, ssl, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path

HOUR = 3600000
DAY = 24 * HOUR
WARM = 180
DAYS = 90
SYMS = ('BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT')
BASE = "https://fapi.binance.com"
DEMO = "https://demo-fapi.binance.com"

def ms():
    return time.time_ns() // 1000000

def stamp(t):
    return datetime.fromtimestamp(t/1000, timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

def number(n):
    v = float(n)
    if not math.isfinite(v):
        raise ValueError("非有限数值")
    return v

def positive(n):
    v = number(n)
    if v <= 0:
        raise ValueError("行情价格或数量无效")
    return v

def fmt(v):
    return format(D(str(v)), 'f')

def step(price, tick, up=False):
    x, y = D(str(price)), D(str(tick))
    return float((x/y).to_integral_value(rounding=ROUND_UP if up else ROUND_DOWN)*y)

class APIError(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(f'币安请求失败，代码 {code}。请检查网络、权限与本机时间。')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None

class Client:
    def __init__(self, mode="paper", key="", secret=""):
        self.mode = mode
        self.base = DEMO if mode == "demo" else BASE
        self.key, self.secret = key, secret
        self.ssl = ssl.create_default_context()

    def call(self, path, params=None, method='GET', signed=False):
        p = dict(params or {})
        headers = {'User-Agent':'TideFutures/1.0','Cache-Control':'no-cache'}
        if signed:
            if self.mode not in ('live','demo') or not self.key or not self.secret:
                raise RuntimeError('未授权的交易请求')
            p.update(timestamp=ms(), recvWindow=5000)
            headers['X-MBX-APIKEY'] = self.key
        elif method != 'GET':
            raise RuntimeError('公开接口只读')
        data = urllib.parse.urlencode(p).encode('ascii')
        if signed:
            data += b'&signature=' + hmac.new(self.secret.encode(), data, hashlib.sha256).hexdigest().encode()
        url = self.base + '/fapi/' + path
        if method != 'POST' and data:
            url += '?' + data.decode('ascii')
        req = urllib.request.Request(url, data=data if method == 'POST' else None, headers=headers, method=method)
        opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=self.ssl))
        try:
            with opener.open(req, timeout=10) as res:
                obj = json.load(res)
        except urllib.error.HTTPError as err:
            code = err.code
            try:
                code = int(json.load(err)['code'])
            except Exception:
                pass
            raise APIError(code) from None
        except (OSError, ValueError, EOFError) as err:
            raise APIError(type(err).__name__) from None
        if isinstance(obj, dict) and int(obj.get('code',0)) < 0:
            raise APIError(obj['code'])
        return obj

    def signed(self, path, method='GET', **args):
        return self.call(path, args, method, True)

    def clock(self):
        t = int(self.call('v1/time')['serverTime'])
        if abs(ms()-t) > (12000 if self.mode=='paper' else 3500):
            raise RuntimeError('交易所时间与本机偏差过大，请同步系统时钟')
        return t

    def rules(self):
        info = self.call('v1/exchangeInfo')
        out = {}
        for s in info['symbols']:
            if s['symbol'] not in SYMS:
                continue
            if (s['status']!='TRADING' or s['contractType']!='PERPETUAL'
                    or s['marginAsset']!='USDT' or s['quoteAsset']!='USDT'):
                continue
            f = {a['filterType']:a for a in s['filters']}
            lots = [f['LOT_SIZE'], f['MARKET_LOT_SIZE']]
            out[s['symbol']] = dict(tick=positive(f['PRICE_FILTER']['tickSize']),
                step=max(float(q['stepSize']) for q in lots),
                minqty=max(float(q['minQty']) for q in lots),
                maxqty=min(positive(q['maxQty']) for q in lots),
                minimum=positive(f['MIN_NOTIONAL']['notional']))
        if set(out)!=set(SYMS):
            raise RuntimeError('合约暂停或交易规则不完整')
        return out

    def marks(self):
        d = {}
        for m in self.call('v1/premiumIndex'):
            if m['symbol'] in SYMS:
                d[m['symbol']] = dict(price=positive(m['markPrice']), rate=number(m['lastFundingRate']),
                    next=int(m['nextFundingTime']), ts=int(m['time']))
        if set(d)!=set(SYMS) or any(abs(ms()-m['ts'])>30000 for m in d.values()):
            raise RuntimeError("标记价格缺失或超过 30 秒，暂停交易")
        return d

    def bars(self, s, start, count):
        bars = []
        for lo in range(0,count,1000):
            n = min(count-lo,1000)
            ts = start + lo*HOUR
            data = self.call('v1/markPriceKlines', dict(symbol=s, interval='1h', startTime=ts,
                    endTime=ts+n*HOUR-1, limit=n))
            if len(data)!=n:
                raise RuntimeError(f'{s} 缺少历史 K 线')
            for j,row in enumerate(data):
                t = int(row[0])
                o,h,l,c = map(positive,row[1:5])
                if t!=ts+j*HOUR or int(row[6])!=t+HOUR-1 or min(o,c)<l or max(o,c)>h:
                    raise RuntimeError(f'{s} K 线不连续或价格异常')
                bars.append([t,o,h,l,c])
        return bars

    def funding(self,s,start,end):
        out = []
        while start<=end:
            rows = self.call('v1/fundingRate',dict(symbol=s,startTime=start,endTime=end,limit=1000))
            for r in rows:
                t = int(r['fundingTime'])
                if not start<=t<=end or (out and t<=out[-1][0]):
                    raise RuntimeError('资金费时间异常')
                out.append([t, number(r['fundingRate']),positive(r['markPrice'])])
            if len(rows)<1000:
                break
            start = out[-1][0]+1
        return out

def parallel(fn):
    with futures.ThreadPoolExecutor(max_workers=5) as pool:
        return dict(zip(SYMS,pool.map(fn,SYMS)))

def download(dest):
    api = Client()
    end = api.clock()//DAY*DAY
    first = end-DAYS*DAY
    rules = api.rules()
    def chart(s):
        for trial in range(3):
            try:
                bars = api.bars(s,first-WARM*HOUR,DAYS*24+WARM)
                rates = api.funding(s,first,end-1)
                if not rates or any(b-a>9*HOUR for a,b in zip([first]+[r[0] for r in rates],[r[0] for r in rates]+[end])):
                    raise RuntimeError("历史资金费率不连续")
                print(s, len(bars), 'bars,', len(rates),'funding records', flush=True)
                return dict(bars=bars,rates=rates)
            except (APIError,RuntimeError):
                if trial==2: raise
                time.sleep(3)
    obj = dict(from_ms=first,to_ms=end, rules=rules, data=parallel(chart),source=BASE)
    tmp = dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,allow_nan=False,separators=(',',':')),encoding='utf-8')
    tmp.replace(dest)
    print(stamp(first),'to',stamp(end),'UTC')

if __name__=='__main__':
    download(Path(__file__).resolve().parent/'sample'/'history.json')

