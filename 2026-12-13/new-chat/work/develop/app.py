"""Tide Futures | local dashboard, paper trading and opt-in Binance execution."""
import argparse, csv, getpass, hashlib, io, json, os, secrets, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from contextlib import contextmanager
from market import Client, HOUR, DAY, WARM, SYMS, ms, stamp, parallel, APIError, download
from strategy import (DEFAULTS, validate, signal, state, note, watch, record, equity, candidate,
                      unreal, paper_step, fund, replay, LEVERAGE)
from broker import Broker, Guard, require

ROOT = Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
ASSETS = Path(__file__).resolve().parent
MODES = {'paper':'本地模拟','demo':'币安合约测试网','live':'真实资金 · 币安实盘'}
RUN = ROOT/'runtime'
ORIGINAL = ASSETS/'sample'/'history.json'
HISTORY = RUN/'history.json' if (RUN/'history.json').is_file() else ORIGINAL

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def write(p,obj):
    tmp=p.with_suffix('.writing')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,p)

def export(rows):
    f=io.StringIO(newline='')
    cw=csv.writer(f)
    cw.writerow(['时间 UTC','合约','动作','数量','价格 USDT','模拟手续费 USDT','模拟净损益 USDT','原因'])
    for r in rows:
        cw.writerow([round(r[k],10) if isinstance(r[k],float) else r[k] for k in
                     ('time','symbol','action','quantity','price','fee','net','reason')])
    return f.getvalue().encode('utf-8-sig')

@contextmanager
def instance(mode):
    if os.name=='nt':
        import ctypes as ct
        from ctypes import wintypes as wt
        lib=ct.WinDLL("kernel32",use_last_error=True)
        lib.CreateMutexW.argtypes=(wt.LPVOID,wt.BOOL,wt.LPCWSTR)
        lib.CreateMutexW.restype=wt.HANDLE
        lib.CloseHandle.argtypes=(wt.HANDLE,)
        h=lib.CreateMutexW(None,False,'Local\\TideFutures1_'+mode)
        err=ct.get_last_error()
        if not h or err==183:
            if h: lib.CloseHandle(h)
            raise RuntimeError('这个模式已经在运行，请查看之前的窗口')
        try: yield
        finally: lib.CloseHandle(h)
    else:
        import fcntl
        with (RUN/(mode+'.lock')).open('a') as fh:
            fcntl.flock(fh,fcntl.LOCK_EX|fcntl.LOCK_NB)
            yield

def report(st):
    return dict(initial=st['initial'],balance=st['wallet'],dd=st['dd'],closed=st['closed'],
                wins=st['wins'],funding=st['funding'],fees=st['fees'],curve=st['curve'],
                trades=st['trades'][-100:][::-1],start=st['curve'][0][0],end=st['t'])

class Engine:
    def __init__(self,api,cfg,root):
        self.api,self.mode,self.cfg=api,api.mode,cfg
        self.stop=threading.Event()
        self.lock=threading.RLock()
        self.file=root/(self.mode+'.json')
        self.st=read(self.file) if self.file.exists() else state(cfg['paper_balance'] if self.mode=='paper' else 0)
        self.broker=None
        if self.mode!='paper':
            fingerprint=hashlib.sha256(api.key.encode()).hexdigest()
            require(self.st.get('account',fingerprint)==fingerprint,'密钥与该目录保存的账户标识不同，请使用原专用账户')
            self.st['account']=fingerprint
            self.broker=Broker(api,self.st,cfg,self.persist)
        self.sigs,self.marks,self.rules={},{},{}
        self.signal_time=self.rule_time=self.funding_time=0
        self.message='连接币安行情中'
        self.status='wait'
        self.view={}
        self.publish()

    def persist(self):
        write(self.file,self.st)

    def publish(self):
        st=self.st
        prices={s:m['price'] for s,m in self.marks.items()}
        ok=bool(prices) and set(st['pos'])<=prices.keys()
        eq=equity(st,prices) if ok or not st['pos'] else None
        rows=[]
        pos=[]
        for s in SYMS:
            if s not in prices or s not in self.sigs: continue
            m=self.marks[s]
            sig=self.sigs[s]
            _,why=candidate(st,self.cfg,s,sig,ms(),m['price'],self.rules[s],eq)
            rows.append(dict(sym=s,**m,**sig,action=why))
            if s in st['pos']:
                p=st['pos'][s]
                pos.append(dict(sym=s,price=m['price'],q=p['q'],entry=p['entry'],
                         stop=p['stop'],take=p['take'],pnl=unreal(p,m['price'])))
        self.view=dict(mode=self.mode,status=self.status,message=self.message,updated=st['t'],
                config=self.cfg,marks=rows,pos=pos,initial=st['initial'],equity=eq,
                wallet=st['wallet'],daily=eq-st['start'] if eq is not None and st['day']>=0 else None,
                brake=st['brake'],halt=st['halt'],paused=st['paused'],events=st['events'][:30],
                trades=st['trades'][-100:][::-1],curve=st['curve'][-672:],leverage=LEVERAGE,
                fees=st['fees'],funding=st['funding'],npositions=len(st['pos']))

    def pause(self,paused):
        with self.lock:
            self.st['paused']=paused
            note(self.st,ms(),'手动暂停新开仓' if paused else '已解除手动暂停')
            self.persist()
            self.publish()

    def tick(self):
        api=self.api
        t=ms()
        bar=t//HOUR*HOUR
        if bar!=self.signal_time or not self.rules:
            t=api.clock()
            bar=t//HOUR*HOUR
            if not self.rules or t-self.rule_time>=HOUR:
                self.rules=api.rules()
                self.rule_time=t
            def snap(s):
                bars=api.bars(s,bar-WARM*HOUR,WARM)
                return dict(**signal(bars),trail=[r[4] for r in bars[-24:]])
            self.sigs=parallel(snap)
            self.signal_time=bar
        rates={}
        if not self.broker and self.st['pos'] and t-self.funding_time>=300000:
            for s,p in self.st['pos'].items():
                rates[s]=api.funding(s,p.get('fund_at',p['since'])+1,t)
            self.funding_time=t
        marks=api.marks()
        now=ms()
        if now//HOUR*HOUR!=bar or min(m['ts'] for m in marks.values())<bar:
            raise RuntimeError('等待整点行情与已收盘 K 线对齐')
        with self.lock:
            if self.stop.is_set(): return
            self.marks={s:marks[s] for s in SYMS}
            prices={s:m['price'] for s,m in marks.items()}
            st=self.st
            if self.broker:
                self.broker.cycle(self.sigs,self.marks,self.rules,self.stop)
            else:
                for s,items in rates.items():
                    for row in items: fund(st,s,*row)
                paper_step(st,self.cfg,now,self.sigs,prices,self.rules)
            eq=equity(st,prices)
            watch(st,self.cfg,now,eq)
            record(st,now,eq)
            self.persist()
            self.status='ok' if not st['halt'] else 'halt'
            self.message=st['halt'] or '已同步标记价格'
            self.publish()

    def run(self,once=False):
        errors=0
        while not self.stop.is_set():
            try:
                self.tick()
                errors=0
                if self.view['status']=='ok':
                    print(stamp(ms()),'UTC  |  权益', round(self.view['equity'],4),'USDT  |  持仓',len(self.st['pos']),flush=True)
            except Exception as e:
                errors+=1
                with self.lock:
                    self.message=str(e) if isinstance(e,(RuntimeError,ValueError)) else type(e).__name__+'，检查本机存储、行情和交易接口'
                    self.status='halt' if self.st['halt'] or self.st['pending'] or isinstance(e,Guard) else 'error'
                    if isinstance(e,Guard) and not self.st['halt']:
                        self.st['paused']=True
                        self.persist()
                    self.publish()
                print('暂停本轮交易：',self.message,flush=True)
                if once: raise
            if once: return
            if self.st['halt'] or self.st['pending']:
                print('安全锁定。请立即登录币安核对仓位、委托及保护单。',flush=True)
                return
            delay=max(self.cfg['poll_seconds'], min(300,15*2**min(errors,5))) if errors else self.cfg['poll_seconds']
            self.stop.wait(delay)

def dashboard(engine,bt):
    token=secrets.token_urlsafe(24)
    prefix='/'+token+'/'
    cache={name:(ASSETS/'web'/name).read_bytes() for name in ['index.html','style.css','ui.js']}
    mime={'index.html':'text/html','style.css':'text/css','ui.js':'text/javascript'}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,data,ctype='application/json',download_name=''):
            self.send_response(200)
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Type',ctype+'; charset=utf-8')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            if download_name: self.send_header('Content-Disposition','attachment; filename="'+download_name+'"')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def valid(self):
            return self.headers.get('Host')==host and self.path.startswith(prefix)
        def do_GET(self):
            if not self.valid(): return self.send_error(404)
            name=self.path[len(prefix):] or 'index.html'
            if name in cache: return self.send(cache[name],mime[name])
            if name=='state': obj=engine.view
            elif name=='report': obj=report(bt)
            elif name in ('trades.csv','replay.csv'):
                return self.send(export((bt if name=='replay.csv' else engine.st)['trades'][:]),'text/csv',name)
            else: return self.send_error(404)
            self.send(json.dumps(obj,allow_nan=False,ensure_ascii=False).encode())
        def do_POST(self):
            if not self.valid() or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Tide')!='local':
                return self.send_error(403)
            cmd=self.path[len(prefix):]
            if cmd in ('pause','resume'):
                engine.pause(cmd=='pause')
            elif cmd=='quit':
                self.send(b'{}')
                engine.stop.set()
                return
            else: return self.send_error(404)
            self.send(b'{}')
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    return server,'http://'+host+prefix

def main():
    parser=argparse.ArgumentParser(description='潮汐 · 币安 U 本位合约交易助手')
    parser.add_argument('--mode',choices=MODES,default='paper')
    parser.add_argument('--once',action='store_true',help='仅执行一次模拟轮询')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--backtest',action='store_true')
    parser.add_argument('--refresh-history',action='store_true')
    parser.add_argument('--recover-flat',action='store_true',help='仅在手动核对并清空所有持仓/委托后解锁')
    args=parser.parse_args()
    mode=args.mode
    RUN.mkdir(exist_ok=True)
    config_path=ROOT/'config.json'
    if not config_path.exists():
        config_path.write_text(json.dumps(DEFAULTS,indent=2)+'\n',encoding='utf-8')
    cfg=validate(read(config_path))
    history=HISTORY
    if args.refresh_history:
        history=RUN/'history.json'
        with instance('download'): download(history)
    bt=replay(read(history),cfg)
    if args.backtest or args.refresh_history:
        (RUN/'backtest.csv').write_bytes(export(bt['trades']))
        print(f"期末 {bt['wallet']:.4f} USDT | 最大回撤 {bt['dd']:.2%} | 平仓 {bt['closed']} | 已导出 runtime/backtest.csv")
        return
    with instance(mode):
        print('潮汐  /  TIDE FUTURES    '+MODES[mode]+'    30x 全仓 · 单向持仓 · 可多可空')
        print('仅运行时自动管理。关闭此窗口会停止程序，不会平仓。')
        if mode=='paper':
            require(not args.recover_flat,'模拟模式不使用此功能')
            api=Client()
        else:
            require(sys.stdin.isatty() and not args.once,'交易所模式必须在本机控制台手动启动')
            print('请使用专用的币安 U 本位账户。五个交易对都需要预设全仓 30 倍。')
            print('名义价值上限每笔 %.2f%% 且不超过 %.2f USDT，最多 %d 仓。' %
                (100*cfg['notional_fraction'],cfg['max_order_usdt'],cfg['max_positions']))
            print('全仓可能损失全部合约余额。市价单和保护单不保证成交，断网或退出不会平仓。')
            print('不要将密钥发给别人。仅使用本模式的 HMAC Key，禁止提现及转账。')
            k=getpass.getpass('API Key（隐藏）: ').strip()
            secret=getpass.getpass('API Secret（隐藏）: ').strip()
            require(k and secret,'密钥不能为空')
            api=Client(mode,k,secret)
        engine=Engine(api,cfg,RUN)
        if engine.broker:
            api.clock()
            asset,pos,orders=engine.broker.inspect()
            print('USDT 权益',asset['marginBalance'],' | 交易所仓位',pos,' | 条件单数量',len(orders))
            if args.recover_flat:
                require(not pos and not orders,'检测到仓位或委托，无法解锁')
                require(input('确认已在交易所核对所有历史订单且无在途委托。输入 RESET FLAT 解锁并保持暂停: ')=='RESET FLAT','已取消')
                asset,pos,orders=engine.broker.inspect()
                require(not pos and not orders,'仓位或委托发生变化')
                engine.st.update(halt='',pending=None,pos={},paused=True,cool={s:ms()+6*HOUR for s in SYMS})
                note(engine.st,ms(),'人工核对空仓后解锁，保持暂停')
                engine.persist()
                return
            require(not engine.st['halt'] and not engine.st['pending'],'存在待核对订单，按说明书处理，不会自动补单')
            require(set(pos)<=set(engine.st['pos']),'不接管账户已有持仓')
            confirm='LIVE 30X CROSS' if mode=='live' else 'DEMO 30X CROSS'
            require(input(f'启动{MODES[mode]}，精确输入 {confirm} 继续，回车退出: ')==confirm,'已取消')
            engine.broker.sync()
        if args.once:
            engine.run(True)
            return
        server,url=dashboard(engine,bt)
        print('本机面板  '+url+'\n停止请按 Ctrl+C 或用面板的停止按钮。',flush=True)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        worker=threading.Thread(target=engine.run)
        worker.start()
        try:
            if not args.no_browser:
                try: webbrowser.open(url)
                except (OSError,webbrowser.Error): print('请手动打开上面的本机网址')
            while not engine.stop.wait(1): pass
        except KeyboardInterrupt: pass
        finally:
            engine.stop.set()
            print('等待在途操作完成，已有仓位不会主动平仓…',flush=True)
            server.shutdown()
            server.server_close()
            worker.join()

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: pass
    except Exception as exc:
        print('未启动或已停止：',str(exc) if isinstance(exc,(RuntimeError,ValueError,OSError)) else type(exc).__name__)
        if getattr(sys,'frozen',False) and sys.stdin.isatty(): input('按回车关闭')
        sys.exit(1)

