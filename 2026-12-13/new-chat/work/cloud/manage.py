"""Windows operator for Tide50 Cloud. This helper never reads Binance credentials."""
import os,sys,ctypes as C,json,hashlib,secrets,datetime,re,shutil,subprocess,urllib.request as u,urllib.error as ue
import io,csv,time,webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.update(WRANGLER_SEND_METRICS='false',WRANGLER_HIDE_BANNER='true',NO_COLOR='1')
PRIVATE=ROOT/'.private'
REPORT=ROOT/'cloud-report'
WRANGLER=ROOT/'node_modules/wrangler/bin/wrangler.js'
KEY=PRIVATE/'control.dpapi'
WORKER=PRIVATE/'worker-name'
ADDR=PRIVATE/'address'
ACTIVE=ROOT/'wrangler.active.json'
START,DEADLINE=1797100225992,1798396225992
def cn(ms):return datetime.datetime.fromtimestamp(ms/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def check(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,data):
    tmp=p.with_suffix(p.suffix+'.writing')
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
    check(KEY.exists(),'未配置。请先运行 01 部署。')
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
    save(ACTIVE,json.dumps(config))
    return name
def install():
    if not shutil.which('node.exe') and os.environ.get('LOCALAPPDATA'):
        local=Path(os.environ['LOCALAPPDATA'])/'rea-agents-runner/node'
        if (local/'node.exe').is_file():os.environ['PATH']=str(local)+os.pathsep+os.environ['PATH']
    node=shutil.which('node.exe');npm=shutil.which('npm.cmd')
    check(node and npm,'需要 Node.js 24 LTS。请到 https://nodejs.org/ 安装后重开程序。')
    check(int(subprocess.check_output([node,'-p','process.versions.node.split(".")[0]']))>=22,'请升级至 Node.js 24 LTS。')
    if not WRANGLER.is_file():
        subprocess.run([npm,'ci','--no-fund','--no-audit'],check=True)
    return [node,str(WRANGLER)]
def locate():
    src=ROOT.parent/'Tide50/data/state.json'
    choice=PRIVATE/'source'
    if choice.exists():src=Path(choice.read_text(encoding='utf-8'))
    if not src.is_file():
        print('请在窗口中选择原 Tide50 目录下的 data/state.json，不要选 progress.json。')
        from tkinter import Tk,filedialog
        root=Tk();root.withdraw()
        src=Path(filedialog.askopenfilename(title='Tide50 / data / state.json',filetypes=[('模拟账本','state.json')]))
        root.destroy()
    check(src.name=='state.json' and src.is_file(),'未选择原模拟账本')
    seed(src)
    return src
def seed(src):
    d=read(src)
    check(d.get('mode')=='paper' and not d.get('complete') and d.get('start')==START and d.get('end')==DEADLINE and not (src.parent/'STOP').exists(),'仅接受本轮未结算的本地模拟账本。')
    check(time.time()*1000<DEADLINE,'本轮实验已到期，禁止重新启动。')
    allowed='start end last complete mode digest accounts quotes count missed largest issues gaps events rates next_fund reason message pid'.split()
    return {k:d[k] for k in allowed}
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def call(path,data=None):
    check(ADDR.exists(),'未部署，请先运行 01 部署。')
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
    check(d and d['mode']=='paper' and d['start']==START and d['end']==DEADLINE,'无有效的云端记录')
    REPORT.mkdir(exist_ok=True)
    data=json.dumps(d,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    save(REPORT/'snapshot.json',data)
    template=(ROOT/'template.html').read_text(encoding='utf8')
    save(REPORT/'index.html',template.replace('__DATA__',data))
    fills=[];curve=[]
    lines=['# 潮汐 · 云端模拟结算','',f'原始起点 {cn(d["start"])}，最后有效行情 {cn(d["last"])}，均为北京时间。',d.get('reason',''),
           f'合计 {d["count"]} 次有效快照，其中云端 {d["cloudCount"]} 次。超过 150 秒的间隔 {len(d["gaps"])} 次。','']
    for k,n in [('breakout','顺势突破'),('base','原版均线')]:
        a=d['accounts'][k]
        fills.extend([[cn(row[0]),n,*row[1:]] for row in a['ledger']])
        curve.extend([[cn(t),n,x] for t,x in a['curve']])
        lines.append(f'- {n} · 权益 {a["eq"]:.5f} U，盈亏 {a["eq"]-50:+.5f} U，最大回撤 {a["dd"]:.2%}，平仓 {a["closed"]} 笔，盈利 {a["wins"]} 笔，手续费 {a["fees"]:.5f} U，资金费 {a["funding"]:+.5f} U。')
    for file,head,rows in [('trades.csv','北京时间 组别 合约 动作 有向数量 成交价 手续费 平仓所含资金费 平仓净盈亏 原因',fills),('equity.csv','北京时间 组别 权益USDT',curve)]:
        buf=io.StringIO(newline='');w=csv.writer(buf);w.writerow(head.split());w.writerows(sorted(rows))
        try:save(REPORT/file,'\ufeff'+buf.getvalue())
        except PermissionError:print('请关闭 Excel 再刷新',file)
    if d['complete']:save(REPORT/'final.md','\n'.join(lines))
    print(cn(d['last']),'· 云端有效采样',d['cloudCount'],'·',d['message'] or d['reason'] or '正常')
    return d
def deploy():
    check(time.time()*1000<DEADLINE,'原实验已到期，未部署。')
    src=locate()
    print('将部署仅模拟的 Cloudflare Worker 与一个 SQLite Durable Object，上传最新模拟账本。')
    print('请选择已确认的 Workers Free 免费账户。不会开通付费服务，不会接触交易账户。')
    check(input('确认使用自己的免费账户，输入 FREE 继续，回车取消：').strip()=='FREE','已取消')
    cli=install()
    name=init()
    save(PRIVATE/'source',str(src))
    print('部署名称',name)
    subprocess.run([*cli,'login','--use-keyring'],check=True)
    result=subprocess.run([*cli,'deploy','--config',ACTIVE.name],stdout=subprocess.PIPE,encoding='utf8',errors='replace')
    print(result.stdout)
    check(result.returncode==0,'请核对账户授权及 workers.dev 子域名后重试。')
    match=re.search(r'https://'+re.escape(name)+r'\.[a-zA-Z0-9-]+\.workers\.dev',result.stdout)
    addr=match.group(0) if match else input('粘贴本次部署显示的 https://…workers.dev 地址：').strip().rstrip('/')
    check(re.fullmatch('https://'+re.escape(name)+r'\.[a-zA-Z0-9-]+\.workers\.dev',addr),'只接受本次创建的 workers.dev 地址')
    save(ADDR,addr)
    print('等待路由生效，验证数据源…')
    for idx in range(7):
        try:status=call('snapshot');break
        except Exception:
            if idx>=6:raise
            time.sleep(5)
    if not status['state']:
        status=call('start',seed(src))
    d=output(status)
    check(not d['complete'] and status.get('next'),'该云端实验已停止，不会重开。')
    count=d['cloudCount']
    print('正在等候下一次云端自主采样，最长约三分钟。关闭本窗口不影响已经启动的云端进程。')
    limit=time.monotonic()+185
    while time.monotonic()<limit:
        time.sleep(12)
        status=call('snapshot');d=output(status)
        if d['cloudCount']>count and status.get('next') and not d['complete']:
            print('云端定时采样已验证。请使用 02 查看云端结果，本地实验仍独立存在。')
            webbrowser.open((REPORT/'index.html').as_uri());return
    raise RuntimeError('尚未确认云端连续采样。检查 02 面板；若服务区域不可用请保留本地版本。')
def main():
    cmd=sys.argv[1]
    if cmd=='deploy':return deploy()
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

