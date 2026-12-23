"""Shared trading rules. Positions use signed quantities (+long / -short)."""
import json, math
from market import HOUR, DAY, WARM, SYMS, positive, number, step, stamp

DEFAULTS = dict(paper_balance=1000, notional_fraction=0.15, max_order_usdt=150,
                max_positions=3, stop_fraction=0.015, take_fraction=0.03,
                daily_loss_fraction=0.02, fee_fraction=0.0005, slippage_fraction=0.0003,
                poll_seconds=30)
LEVERAGE = 30

def validate(cfg):
    if cfg.keys()!=DEFAULTS.keys():
        raise ValueError('配置字段不匹配，请参照默认配置')
    ranges = dict(paper_balance=(50,10000000), notional_fraction=(0.001,0.25),
        max_order_usdt=(5,1000),max_positions=(1,3),stop_fraction=(0.003,0.05),
        take_fraction=(0.005,0.15),daily_loss_fraction=(0.001,0.05),
        fee_fraction=(0,0.01),slippage_fraction=(0,0.02),poll_seconds=(15,120))
    for k,(low,high) in ranges.items():
        if type(cfg[k]) not in (int,float) or not low<=cfg[k]<=high:
            raise ValueError(f'{k} 超出范围 {low} ~ {high}')
    if type(cfg['max_positions'])!=int or type(cfg['poll_seconds'])!=int:
        raise ValueError('持仓上限和轮询时间必须是整数')
    return cfg

def signal(bars):
    # Only fully closed bars enter this function. Fixed warm-up in replay and online.
    if len(bars)!=WARM:
        raise ValueError('缺少已收盘 K 线')
    fast = slow = bars[0][4]
    for row in bars[1:]:
        prev = fast-slow
        fast += (row[4]-fast)*2/21
        slow += (row[4]-slow)*2/61
    side = 1 if prev<=0 and fast>slow else (-1 if prev>=0 and fast<slow else 0)
    return dict(fast=fast,slow=slow,side=side,close=bars[-1][4],bar=bars[-1][0]+HOUR)

def state(balance):
    return dict(wallet=balance,initial=balance,day=-1,start=balance,brake=False,
        peak=balance,dd=0,paused=False,pos={},last={},cool={},fees=0,funding=0,
        trades=[],events=[],curve=[],pending=None,halt='',t=0,closed=0,wins=0)

def note(st,t,msg):
    st['events'] = [[t,msg]]+st['events'][:79]

def unreal(p,px):
    return (px-p['entry'])*p['q']

def equity(st,prices):
    return st['wallet']+sum(unreal(p,prices[s]) for s,p in st['pos'].items())

def watch(st,cfg,t,eq):
    if st['day']!=t//DAY:
        st.update(day=t//DAY,start=eq,brake=False)
    if eq<=st['start']*(1-cfg['daily_loss_fraction']) and not st['brake']:
        st['brake']=True
        note(st,t,'触发日亏损限制，UTC 次日恢复开仓，继续管理已有仓位')
    st['peak']=max(st['peak'],eq)
    st['dd']=max(st['dd'],1-eq/st['peak'])
    if eq<=0: st['halt']='权益耗尽'

def record(st,t,eq):
    st['t']=t
    row=[t,round(eq,6)]
    if st['curve'] and st['curve'][-1][0]//900000==t//900000:
        st['curve'][-1]=row
    else:
        st['curve'].append(row)
    if len(st['curve'])>3000: del st['curve'][:-3000]

def levels(entry,d,r,cfg):
    stop = step(entry*(1-d*cfg['stop_fraction']),r['tick'],up=d>0)
    take = step(entry*(1+d*cfg['take_fraction']),r['tick'],up=d<0)
    if not (0<stop and 0<take and (entry-stop)*d>0 and (take-entry)*d>0):
        raise ValueError('保护价格无效')
    return stop,take

def size(eq,price,r,cfg):
    cap = min(eq*cfg['notional_fraction'],cfg['max_order_usdt'])
    qty = step(max(0,cap)/price,r['step'])
    if not (r['minqty']<=qty<=r['maxqty']) or qty*price<r['minimum']*1.005:
        return 0
    return qty

def candidate(st,cfg,s,sig,now,px,r,eq):
    if st['halt'] or st['pending']: return 0,'安全锁定'
    if s in st['pos']: return 0,'持仓中'
    if st['paused'] or st['brake']: return 0,'暂停开仓'
    if now<st['cool'].get(s,0): return 0,'冷却中'
    if not sig['side']: return 0,'等待交叉'
    if not 0<=now-sig['bar']<900000: return 0,'信号过期'
    if sig['bar']<=st['last'].get(s,0): return 0,'已处理'
    if abs(px/sig['close']-1)>0.01: return 0,'偏离信号价'
    if len(st['pos'])>=cfg['max_positions']: return 0,'已达仓位上限'
    qty=size(eq,px,r,cfg)
    if not qty: return 0,'低于下单门槛'
    return qty*sig['side'],('开多' if sig['side']>0 else '开空')

def exit_reason(p,sig,px):
    d = 1 if p['q']>0 else -1
    if (px-p['stop'])*d<=0: return '止损'
    if (px-p['take'])*d>=0: return '止盈'
    if (sig['fast']-sig['slow'])*d<=0: return '均线反转'
    return ''

def logtrade(st,t,s,kind,q,px,fee=None,net=None,reason=''):
    st['trades'].append(dict(time=stamp(t),symbol=s,action=kind,quantity=abs(q),
                       price=px,fee=fee,net=net,reason=reason))
    note(st,t,f'{s} · {kind} · {reason}')

def paper_open(st,cfg,s,t,sig,px,r,q):
    d=1 if q>0 else -1
    entry=px*(1+d*cfg['slippage_fraction'])
    stop,take=levels(entry,d,r,cfg)
    fee=abs(q)*entry*cfg['fee_fraction']
    st['fees']+=fee
    st['wallet']-=fee
    st['pos'][s]=dict(q=q,entry=entry,stop=stop,take=take,since=t,fee=fee,fund=0)
    st['last'][s]=sig['bar']
    logtrade(st,t,s,'开多' if q>0 else '开空',q,entry,fee,None,'EMA 20/60 交叉')

def paper_close(st,cfg,s,t,px,why):
    p=st['pos'].pop(s)
    q=p['q']
    fill=px*(1-(1 if q>0 else -1)*cfg['slippage_fraction'])
    fee=abs(q)*fill*cfg['fee_fraction']
    st['fees']+=fee
    pnl=unreal(p,fill)-fee
    st['wallet']+=pnl
    net=pnl-p['fee']+p['fund']
    st['wins']+=int(net>0)
    st['closed']+=1
    st['cool'][s]=t+6*HOUR
    logtrade(st,t,s,'平多' if q>0 else '平空',q,fill,fee,net,why)

def fund(st,s,t,rate,mark):
    p=st['pos'].get(s)
    if p and t>p.get('fund_at',p['since']):
        change=-p['q']*mark*rate
        st['wallet']+=change
        st['funding']+=change
        p['fund']+=change
        p['fund_at']=t

def paper_step(st,cfg,t,sigs,prices,rules,allow=True):
    watch(st,cfg,t,equity(st,prices))
    for s,p in list(st['pos'].items()):
        why=exit_reason(p,sigs[s],prices[s])
        if why: paper_close(st,cfg,s,t,prices[s],why)
    watch(st,cfg,t,equity(st,prices))
    if allow:
        for s in SYMS:
            q,_=candidate(st,cfg,s,sigs[s],t,prices[s],rules[s],equity(st,prices))
            if q:
                paper_open(st,cfg,s,t,sigs[s],prices[s],rules[s],q)
                watch(st,cfg,t,equity(st,prices))

def replay(obj,cfg):
    st=state(cfg['paper_balance'])
    data=obj['data']
    times={}
    for s in SYMS:
        for t,r,m in data[s]['rates']:
            times.setdefault(t//HOUR,[]).append((s,t,r,m))
    t0,end=obj['from_ms'],obj['to_ms']
    for i,t in enumerate(range(t0,end,HOUR),WARM):
        row={s:data[s]['bars'][i] for s in SYMS}
        if not all(b[0]==t for b in row.values()): raise ValueError('回测时间错位')
        prices={s:b[1] for s,b in row.items()}
        sigs={s:signal(data[s]['bars'][i-WARM:i]) for s in SYMS}
        watch(st,cfg,t,equity(st,prices))
        for args in times.get(t//HOUR,[]): fund(st,*args)
        if t==t0: record(st,t,cfg['paper_balance'])
        paper_step(st,cfg,t,sigs,prices,obj['rules'])
        for s,p in list(st['pos'].items()):
            _,o,h,l,c=row[s]
            # No intrabar path information. Resolve a double hit against the trader.
            if (l<=p['stop'] if p['q']>0 else h>=p['stop']):
                paper_close(st,cfg,s,t+HOUR-1,p['stop'],'止损')
            elif (h>=p['take'] if p['q']>0 else l<=p['take']):
                paper_close(st,cfg,s,t+HOUR-1,p['take'],'止盈')
            elif t+HOUR==end:
                paper_close(st,cfg,s,t+HOUR-1,c,'期末结算')
        eq=equity(st,{s:b[4] for s,b in row.items()})
        watch(st,cfg,t+HOUR-1,eq)
        record(st,t+HOUR-1,eq)
        if st['halt']: break
    return st

