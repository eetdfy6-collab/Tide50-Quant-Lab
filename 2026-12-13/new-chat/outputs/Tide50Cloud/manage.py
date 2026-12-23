"""Windows operator for Tide50 Cloud. This helper never reads Binance credentials."""
import os,sys,ctypes as C,json,hashlib,secrets,datetime,re,shutil,subprocess,urllib.request as u,urllib.error as ue
import io,csv,time,webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.update(WRANGLER_SEND_METRICS='false',WRANGLER_HIDE_BANNER='true',NO_COLOR='1')
PRIVATE=ROOT/'.private'
REPORT=ROOT/'cloud-report-v4'
WRANGLER=ROOT/'node_modules/wrangler/bin/wrangler.js'
KEY=PRIVATE/'control.dpapi'
WORKER=PRIVATE/'worker-name'
ADDR=PRIVATE/'address'
ACTIVE=ROOT/'wrangler.active.json'
RUN='tide50-paper-20261220-v4'
START=int(datetime.datetime.fromisoformat('2026-12-20T00:00:00+08:00').timestamp()*1000)
def cn(ms):return datetime.datetime.fromtimestamp(ms/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def check(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,data):
    tmp=p.with_suffix(p.suffix+f'.{os.getpid()}.writing')
    tmp.write_text(data,encoding='utf-8')
    os.replace(tmp,p)
class Blob(C.Structure):
    _fields_=[('size',C.c_uint32),('data',C.c_void_p)]
def protect(raw,unlock=False):
    src=C.create_string_buffer(raw);inp=Blob(len(raw),C.cast(src,C.c_void_p));out=Blob()
    dll=C.WinDLL('crypt32',use_last_error=True)
    fn=dll.CryptUnprotectData if unlock else dll.CryptProtectData
    if not fn(C.byref(inp),None,None,None,None,1,C.byref(out)):raise C.WinError(C.get_last_error())
    try:return C.string_at(out.data,out.size)
    finally:C.windll.kernel32.LocalFree(C.c_void_p(out.data))
def secret():
    check(KEY.exists(),'缺少本机控制文件。')
    return protect(KEY.read_bytes(),True).decode('ascii')
def init():
    PRIVATE.mkdir(exist_ok=True)
    if not KEY.exists():
        check(not WORKER.exists(),'控制文件缺失。请恢复原目录，避免重复部署。')
        with KEY.open('xb') as f:f.write(protect(secrets.token_urlsafe(32).encode()))
    if not WORKER.exists():save(WORKER,'tide50-'+secrets.token_hex(6))
    name=WORKER.read_text()
    check(re.fullmatch('tide50-[a-f0-9]{12}',name),'名称无效')
    config=read(ROOT/'wrangler.json')
    config.update(name=name,vars={'CONTROL_HASH':hashlib.sha256(secret().encode()).hexdigest()})
    view=PRIVATE/'mobile.dpapi'
    if view.exists():
        config['vars']['VIEW_HASH']=hashlib.sha256(protect(view.read_bytes(),True)).hexdigest()
    save(ACTIVE,json.dumps(config))
    return name
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def call(path,data=None):
    check(ADDR.exists(),'缺少云端地址。')
    host=ADDR.read_text().strip()
    name=WORKER.read_text().strip()
    check(re.fullmatch('https://'+re.escape(name)+r'\.[a-zA-Z0-9-]+\.workers\.dev',host),'云端地址格式不符')
    req=u.Request(host+'/'+path,data=None if data is None else json.dumps(data,allow_nan=False).encode(),
        headers={'Authorization':'Bearer '+secret(),'Content-Type':'application/json','User-Agent':'Tide50Cloud/1'})
    try:
        with u.build_opener(NoRedirect()).open(req,timeout=42) as f:return json.load(f)
    except ue.HTTPError as e:
        try:msg=json.load(e).get('error','')
        except Exception:msg=''
        raise RuntimeError(f'云端 HTTP {e.code} {msg}。未确认成功前请保留本地运行。') from None
def output(resp):
    d=resp.get('state')
    check(d and d['mode']=='paper' and d.get('venue')=='OKX' and d.get('version')==RUN and START<=d['start']<d['end']==1798489789485 and set(d['accounts'])=={'long','short'},'无有效的云端记录')
    REPORT.mkdir(exist_ok=True)
    data=json.dumps(d,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    save(REPORT/'snapshot.json',data)
    template=(ROOT/'template.html').read_text(encoding='utf8')
    save(REPORT/'index.html',template.replace('__DATA__',data))
    fills=[];curve=[]
    lines=['# 潮汐 · OKX 云端模拟结算','',f'原始起点 {cn(d["start"])}，最后有效行情 {cn(d["last"])}，均为北京时间。',d.get('reason',''),
           f'合计 {d["count"]} 次有效快照，其中云端 {d["cloudCount"]} 次。超过 150 秒的间隔 {len(d["gaps"])} 次。','']
    lines.append('第三轮独立波段，两个账户各 50 U，15 分钟放量确认，初版量比至少 1.5，12 月 23 日更新后多单至少 1.5、空单至少 3。新仓只开 BTC、ETH，初始保证金 5 U × 100 倍，开仓名义 500 U。历史旧单保留 30 倍。')
    for k,n in [('long','只做多'),('short','只做空')]:
        a=d['accounts'][k]
        if d.get('swing'):
            update=d['swing']
            lines.append(f"- {n} 自 {cn(update['since'])} 突破与回踩方案生效后，权益变化 {a['eq']-update['before'][k]['eq']:+.5f} U。")
        side=1 if k=='long' else -1
        check(all(side*v['qty']>0 for v in a['positions'].values()),'持仓方向错误')
        policy=d['positionPolicy']
        pending={}
        for row in a['ledger']:
            symbol=row[1]
            if row[7] is None:
                lev=100 if policy['leverage']==100 and row[0]>=policy['since'] else 30
                check(lev!=100 or symbol in ('BTCUSDT','ETHUSDT'),'新单币种错误')
                pending[symbol]=lev
            else:lev=pending.pop(symbol)
            check(row[3]*side>0 and row[9:12]==[5*lev,5,lev],'方向或金额错误')
            extra=row[12:]
            if extra:extra=[cn(extra[0]),extra[1],extra[2],extra[3],cn(extra[4])]
            fills.append([cn(row[0]),n,*row[1:12],*(extra or ['']*5)])
        curve.extend([[cn(t),n,x] for t,x in a['curve']])
        lines.append(f'- {n} · 权益 {a["eq"]:.5f} U，盈亏 {a["eq"]-50:+.5f} U，收益率 {a["eq"]/50-1:+.3%}，最大回撤 {a["dd"]:.2%}，平仓 {a["closed"]} 笔，盈利 {a["wins"]} 笔，手续费 {a["fees"]:.5f} U，资金费 {a["funding"]:+.5f} U。')
    for file,head,rows in [('trades.csv','北京时间 组别 合约 动作 有向数量 成交价 手续费 平仓所含资金费 平仓净盈亏 原因 开仓名义USDT 初始保证金USDT 杠杆倍数 信号收盘 突破边界 确认量比 参考已结算费率 参考费率时间',fills),('equity.csv','北京时间 组别 权益USDT',curve)]:
        buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\n');w.writerow(head.split());w.writerows(sorted(rows,key=lambda row:row[0]))
        try:save(REPORT/file,'\ufeff'+buf.getvalue())
        except PermissionError:print('请关闭 Excel 再刷新',file)
    lines.extend(['','资金费按已发布费率与结算前一根小时线收盘标记价估算。仅为 OKX 模拟，未模拟交易所强平。','',f'累计异常 {d["issues"]} 次，估算缺测 {d["missed"]/60000:.2f} 分钟。'])
    lines.extend(f'- {cn(t)} 至 {cn(v)}' for t,v in d['gaps'])
    if d['complete']:save(REPORT/'final.md','\n'.join(lines))
    if d.get('swing'):
        from review48 import review
        try:save(REPORT/'每两天复核.md',review(d))
        except PermissionError:print('请关闭复核表后再刷新')
    print(cn(d['last']),'· 云端有效采样',d['cloudCount'],'·',d['message'] or d['reason'] or '正常')
    return d
def main():
    cmd=sys.argv[1]
    if cmd=='deploy':print('本目录已部署。请使用 02 查看结果，不会重复部署。');return
    if cmd=='stop':
        check(input('提前结算云端模拟且不再重启？输入 STOP 确认：')=='STOP','已取消')
        output(call('stop',{}));print('云端已结算。资源如不再使用，请按说明在 Cloudflare 控制台移除。');return
    if cmd=='view':
        first=True
        while True:
            d=output(call('snapshot'))
            if first:webbrowser.open((REPORT/'index.html').as_uri());first=False
            if d['complete']:return
            print('此窗口仅更新本地查看副本，关闭不影响云端运行。')
            time.sleep(60)
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
    except Exception as exc:print('操作未完成：',str(exc));sys.exit(1)

