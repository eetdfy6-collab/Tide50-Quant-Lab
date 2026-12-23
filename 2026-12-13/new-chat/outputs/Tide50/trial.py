"""Fifteen-day paired forward experiment. Public read-only data. No private endpoints."""
from pathlib import Path
import os,sys,json,csv,io,time,copy,hashlib,argparse,traceback
sys.dont_write_bytecode=True
from contextlib import contextmanager
from model import (START,SLIP,FEE,account,cycle,finish,mark,indicators,NAMES,funding,sizing)
from public_data import Client,parallel,DAY,HOUR,SYMS,WARM,ms,stamp
HOME=Path(__file__).resolve().parent
DATA=HOME/'data'
FILE=DATA/'state.json'
STOP=DATA/'STOP'
DURATION=15*DAY
POLL=60
PAIR=('breakout','base')
def cn(t):return stamp(t+8*HOUR)
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def atomic(p,content):
    tmp=p.with_suffix(p.suffix+'.'+str(os.getpid())+'.writing')
    with tmp.open('wb') as out:
        out.write(content.encode('utf-8'))
        out.flush()
        os.fsync(out.fileno())
    for attempt in range(4):
        try:os.replace(tmp,p);return
        except PermissionError:
            if attempt==3:raise
            time.sleep(.25)
def js(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def signature():
    return hashlib.sha256((HOME/'model.py').read_bytes()).hexdigest()

@contextmanager
def exclusive():
    with (DATA/'owner.lock').open('a+b') as fh:
        if os.name=='nt':
            import msvcrt
            fh.seek(0);msvcrt.locking(fh.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(fh,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def create(now):
    return dict(start=now,end=now+DURATION,last=0,complete=False,mode='paper',digest=signature(),
                accounts={k:account(k) for k in PAIR},quotes={},count=0,missed=0,largest=0,issues=0,
                gaps=[],events=[],rates={},next_fund=0,reason='',message='',pid=os.getpid())

def event(doc,t,summary):
    doc['events']=([[t,summary]]+doc['events'])[:50]

def rate_settle(a,s,t,rate,px):
    # Apply to the position alive at the event, even when publication of funding was delayed.
    p=a['positions'].get(s)
    if p and p['since']<t:
        funding(a,s,t,rate,px)
        return
    exits=[row for row in a['ledger'] if row[7] is not None]
    for j,(start,end,sym,q) in enumerate(a['realized']):
        if sym==s and start<t<=end:
            line=exits[j]
            delta=-q*rate*px
            a['cash']+=delta;a['funding']+=delta
            a['wins']+=int(line[7]+delta>0)-int(line[7]>0)
            line[6]+=delta;line[7]+=delta
            return

def settle(doc,rates):
    for s,items in rates.items():
        for t,rate,px in items:
            if doc['rates'].get(s,0)>=t or t<doc['start'] or t>=doc['end']:continue
            for a in doc['accounts'].values():rate_settle(a,s,t,rate,px)
            doc['rates'][s]=t

def rate_refresh(api,doc,t):
    start=doc['start']
    needed={row[1] for a in doc['accounts'].values() for row in a['ledger']}
    if needed:
        rates={s:api.funding(s,max(start,doc['rates'].get(s,0)+1),t) for s in sorted(needed)}
        settle(doc,rates)
    doc['next_fund']=min(t+15*60000,(t//HOUR+1)*HOUR+30000)

def advance(doc,t,inds,marks,rules):
    if doc['complete'] or t>=doc['end'] or t<doc['start']:raise ValueError('不在有效观察窗口')
    if doc['last'] and t<=doc['last']:raise ValueError('本机时间发生回退')
    if set(marks)!=set(SYMS) or any(abs(t-m['ts'])>30000 or m['ts']<inds[s]['bar'] or not 0<=t-inds[s]['bar']<HOUR for s,m in marks.items()):
        raise ValueError('行情缺失或不在同一小时，暂停本轮')
    track_gap(doc,t)
    prices={s:m['price'] for s,m in marks.items()}
    for k,a in doc['accounts'].items():
        n=len(a['ledger'])
        cycle(a,t,inds,prices,rules,SLIP,allow=True)
        mark(a,t,prices,True)
        for line in a['ledger'][n:]:event(doc,t,NAMES[k]+' '+line[1]+' '+line[2]+' · '+line[8])
    doc['quotes']={s:dict(price=prices[s],rate=m['rate'],min=rules[s]['minimum'],h4=inds[s]['h4'],
        atr=inds[s]['atr'],trend=1 if inds[s]['fast']>inds[s]['slow'] else -1,
        size=sizing(PAIR[0],doc['accounts'][PAIR[0]]['eq'],prices[s],inds[s],rules[s])[0]) for s,m in marks.items()}
    doc.update(last=t,count=doc['count']+1,message='',pid=os.getpid())
def track_gap(doc,t):
    if not doc['last']:return
    gap=t-doc['last']
    doc['largest']=max(doc['largest'],gap)
    if gap>150000:
        doc['missed']+=gap-60000
        doc['gaps'].append([doc['last'],t])
        event(doc,t,'观测间隔 %.1f 分钟，未补造期间交易'%(gap/60000))

def end_run(doc,t,reason):
    if doc['complete']:return
    cut=min(doc['end'],t)
    track_gap(doc,cut)
    prices={s:m['price'] for s,m in doc['quotes'].items()}
    for a in doc['accounts'].values():
        finish(a,cut,prices)
        a['status']={s:'已结束' for s in SYMS}
    doc.update(complete=True,finished=cut,reason=reason,message='',pid=0)
    event(doc,cut,reason+'，按最后有效标记价和模拟滑点结算，不再开仓')

def summary(doc):
    result=dict(mode='paper',start=cn(doc['start']),deadline=cn(doc['end']),last=cn(doc['last']),
                complete=doc['complete'],finished=cn(doc['finished']) if doc['complete'] else None,
                pid=doc['pid'],observations=doc['count'],errors=doc['issues'],gaps=len(doc['gaps']),
                gap_minutes=round(doc['missed']/60000,2),longest_interval_s=round(doc['largest']/1000),
                message=doc['message'] or doc['reason'],timezone='UTC+08:00',accounts={})
    for k,a in doc['accounts'].items():
        result['accounts'][k]=dict(equity=round(a['eq'],6),pnl=round(a['eq']-START,6),
            return_pct=round((a['eq']/START-1)*100,5),drawdown_pct=round(a['dd']*100,5),
            closed=a['closed'],wins=a['wins'],fees=round(a['fees'],6),funding=round(a['funding'],6),
            positions=list(a['positions']),signals=a['status'])
    return result

def sheet(cols,rows):
    f=io.StringIO(newline='')
    w=csv.writer(f);w.writerow(cols);w.writerows(rows)
    return '\ufeff'+f.getvalue()

def output(doc):
    info=summary(doc)
    atomic(DATA/'progress.json',js(info))
    trades=[];series=[]
    for k,a in doc['accounts'].items():
        trades.extend([[cn(row[0]),NAMES[k],*row[1:]] for row in a['ledger']])
        series.extend([[cn(t),NAMES[k],v] for t,v in a['curve']])
    rows=[('trades.csv',sheet(['北京时间','模拟账户','永续合约','动作','数量（空头为负）','模拟成交价','本次手续费','平仓所含资金费','平仓净盈亏','说明'],sorted(trades))),
          ('equity.csv',sheet(['北京时间','模拟账户','权益 USDT'],sorted(series)))]
    if (HOME/'template.html').is_file():
        page=(HOME/'template.html').read_text(encoding='utf-8')
        data=js(doc).replace('<','\\u003c')
        rows.insert(0,('index.html',page.replace('__DATA__',data)))
    if doc['complete']:
        content=['# 50 USDT · 模拟盘结算','',f"北京时间 {info['start']} 至 {info['finished']} · {doc['reason']}",'',
            f"最后有效报价时间为 {info['last']}。累计 {doc['count']} 次有效快照，超过 150 秒的间隔共 {len(doc['gaps'])} 次，估算缺测 {info['gap_minutes']} 分钟。", '',
            '| 模拟账户 | 期末 U | 净盈亏 U | 收益率 | 最大回撤 | 平仓 | 盈利 | 手续费 U | 资金费 U |',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k,a in info['accounts'].items():
            content.append(f"| {NAMES[k]} | {a['equity']:.4f} | {a['pnl']:+.4f} | {a['return_pct']:+.2f}% | {a['drawdown_pct']:.2f}% | {a['closed']} | {a['wins']} | {a['fees']:.4f} | {a['funding']:+.4f} |")
        content+=['','本次仅在本地模拟。未观测的区间没有补单，期末按最后有效价格加滑点结算。模拟没有覆盖盘口深度、强平或交易所拒单，结果不能直接外推到实盘。']
        rows.insert(0,('final.md','\n'.join(content)))
    for name,payload in rows:
        try:atomic(HOME/name,payload)
        except PermissionError:pass  # Spreadsheets can lock an open CSV. Keep the primary ledger.

def startup():
    if not FILE.exists():
        if (DATA/'plan.json').exists():raise RuntimeError('上次实验状态缺失，请核对原目录，不会自动重置')
        return None
    doc=load(FILE)
    if doc['mode']!='paper' or doc['end']-doc['start']!=DURATION or doc['digest']!=signature():raise RuntimeError('状态或策略版本不一致')
    return doc

def run(once=False):
    doc=startup()
    if doc and doc['complete']:output(doc);return
    if not doc and STOP.exists():return
    api=Client()
    clockbar=0;errors=0
    while True:
        t=ms()
        if doc and (t>=doc['end'] or STOP.exists()):
            end_run(doc,t,'到达 15 天期限' if t>=doc['end'] else '手动结束')
            atomic(FILE,js(doc));output(doc);return
        if STOP.exists():return
        try:
            bar=t//HOUR*HOUR
            if clockbar!=bar:
                bar=api.clock()//HOUR*HOUR
                rules=api.rules()
                inds=parallel(lambda s:indicators(api.bars(s,bar-WARM*HOUR,WARM)))
                clockbar=bar
            work=copy.deepcopy(doc)
            fund_error=''
            if work and t>=work['next_fund']:
                try:rate_refresh(api,work,t)
                except Exception as err:fund_error='资金费暂未同步，下轮重试 · '+type(err).__name__
            prices=api.marks()
            now=ms()
            if STOP.exists() or (doc and now>=doc['end']):continue
            if work is None:
                work=create(now);event(work,now,'新旧两套规则各自以 50 USDT 启动，禁止实盘')
            advance(work,now,inds,prices,rules)
            if fund_error:work['message']=fund_error
            atomic(FILE,js(work));doc=work
            if not (DATA/'plan.json').exists():
                atomic(DATA/'plan.json',js({k:doc[k] for k in ('start','end','digest','mode')}))
            output(doc)
            errors=0
            if once:return
        except Exception as e:
            errors+=1
            msg=type(e).__name__+' · '+str(e)[:180]
            with (DATA/'errors.log').open('a',encoding='utf-8') as out:out.write(cn(ms())+' '+msg+'\n')
            if doc:
                doc['message']=msg;doc['issues']+=1
                if errors in (1,5,20):event(doc,ms(),msg)
                atomic(FILE,js(doc));output(doc)
            if once:raise
        delay=POLL if not errors else min(300,15*2**min(errors,5))
        until=(t+delay*1000) if not errors else ms()+delay*1000
        if doc:until=min(until,doc['end'])
        while not STOP.exists() and ms()<until:time.sleep(min(2,max(0,(until-ms())/1000)))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['run','once','status','stop','render'])
    command=p.parse_args().command
    DATA.mkdir(exist_ok=True)
    if command=='status':
        print(json.dumps(summary(load(FILE)),ensure_ascii=False,indent=2) if FILE.exists() else '尚未启动')
        return
    if command=='stop':STOP.touch()
    if command=='render':output(load(FILE));return
    with exclusive():run(command=='once')
if __name__=='__main__':
    try:main()
    except OSError as e:
        if getattr(e,'winerror',None) in (32,33) or getattr(e,'errno',None) in (13,11):pass
        else:raise

