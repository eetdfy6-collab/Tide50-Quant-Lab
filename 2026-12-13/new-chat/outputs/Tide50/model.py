"""Fixed rules for the paired 50 USDT simulation. No I/O and no exchange orders."""
from public_data import DAY,HOUR,SYMS,WARM,step
from math import sqrt

NAMES={'base':'原版均线','breakout':'顺势突破','pullback':'趋势回踩','range':'震荡回归'}
FEE=0.0005
SLIP=0.0006
START=50.0
def ema(series,period):
    value=series[0]
    for price in series[1:]: value+=(price-value)*2/(period+1)
    return value

def indicators(bars):
    if len(bars)!=WARM: raise ValueError('预热长度不符')
    t=bars[-1][0]+HOUR
    cs=[b[4] for b in bars]
    closes=cs[-180:]
    a=b=closes[0]
    for c in closes[1:]:
        old=a-b; prev_a=a
        a+=(c-a)*2/21
        b+=(c-b)*2/61
    base=1 if old<=0 and a>b else -1 if old>=0 and a<b else 0
    # 4h bars are UTC-aligned. Exclude the still-forming bar.
    h4=[r[4] for r in bars if (r[0]+HOUR)%(4*HOUR)==0]
    hfast,hslow=ema(h4,10),ema(h4,30)
    direct=1 if hfast>hslow and a>b else -1 if hfast<hslow and a<b else 0
    atr=sum(max(bars[i][2],cs[i-1])-min(bars[i][3],cs[i-1]) for i in range(-14,0))/14
    top=max(r[2] for r in bars[-25:-1]); bot=min(r[3] for r in bars[-25:-1])
    brk=1 if direct==1 and c>top else -1 if direct==-1 and c<bot else 0
    pull=1 if direct==1 and cs[-2]<=prev_a and c>a else -1 if direct==-1 and cs[-2]>=prev_a and c<a else 0
    sample=cs[-21:-1]; mid=sum(sample)/20
    gap=2*sqrt(sum((v-mid)**2 for v in sample)/20)
    reb=0
    if abs(a-b)<atr and gap>0:
        if cs[-2]<mid-gap and mid-gap<=c<mid: reb=1
        if cs[-2]>mid+gap and mid+gap>=c>mid: reb=-1
    return dict(bar=t,close=c,fast=a,slow=b,h4=1 if hfast>hslow else -1,atr=atr,mid=mid,
                base=base,breakout=brk,pullback=pull,range=reb)

def account(kind):
    return dict(kind=kind,cash=START,eq=START,high=START,dd=0,fees=0,funding=0,
                day=-1,opening=START,brake=False,rest=0,losses=0,closed=0,wins=0,
                positions={},cool={},taken={},ledger=[],curve=[],realized=[],status={})

def equity(st,prices):
    return st['cash']+sum(p['qty']*(prices[s]-p['entry']) for s,p in st['positions'].items())

def mark(st,t,prices,record=False):
    value=st['eq']=equity(st,prices)
    if t//DAY!=st['day']:
        st.update(day=t//DAY,opening=value,brake=False)
    if value<=0.98*st['opening']: st['brake']=True
    st['high']=max(st['high'],value)
    st['dd']=max(st['dd'],1-value/st['high'])
    if record:
        v=[t,round(value,8)]
        if st['curve'] and st['curve'][-1][0]//900000==t//900000: st['curve'][-1]=v
        else: st['curve'].append(v)

def sizing(kind,eq,px,ind,r,slip=SLIP):
    if kind=='base':
        dist=0.015
        budget=min(150,eq*0.15)
    else:
        dist=max(.012,min(.035,1.8*ind['atr']/ind['close']))
        # Limit size by estimated loss at the stop including both fees & exit slippage.
        budget=min(12.5,eq*.25,eq*.004/(dist+2*FEE+2*slip))
    qty=step(max(0,budget)/px,r['step'])
    if not r['minqty']<=qty<=r['maxqty'] or qty*px<r['minimum']*1.005:qty=0
    return qty,dist

def eligible(st,t,s,px,ind,r,slip=SLIP):
    kind=st['kind']
    qty,dist=sizing(kind,st['eq'],px,ind,r,slip)
    if s in st['positions']:return 0,dist,'管理持仓'
    if st['brake']:return 0,dist,'日亏损暂停'
    if st['rest']>t:return 0,dist,'连亏暂停'
    if st['cool'].get(s,0)>t:return 0,dist,'冷却中'
    if qty==0:return 0,dist,'低于下单门槛'
    if not ind[kind]:return 0,dist,'等待信号'
    if len(st['positions'])>=(3 if kind=='base' else 2):return 0,dist,'仓位已满'
    if ind['bar']<=st['taken'].get(s,0):return 0,dist,'信号已用'
    if not 0<=t-ind['bar']<900000:return 0,dist,'信号已过期'
    if abs(px/ind['close']-1)>.01:return 0,dist,'价格偏离'
    return qty*ind[kind],dist,'开多' if ind[kind]>0 else '开空'

def open_sim(st,t,s,px,ind,r,q,dist,slip=SLIP):
    d=1 if q>0 else -1
    entry=px*(1+d*slip)
    stop=step(entry*(1-d*dist),r['tick'],d>0)
    take=step(entry*(1+d*dist*2),r['tick'],d<0)
    if not stop>0 or (entry-stop)*d<=0 or (take-entry)*d<=0:raise ValueError('价格精度无效')
    fee=entry*abs(q)*FEE
    st['cash']-=fee;st['fees']+=fee
    st['positions'][s]=dict(qty=q,entry=entry,since=t,fee=fee,fund=0,stop=stop,take=take,dist=dist,protected=False)
    st['taken'][s]=ind['bar']
    st['ledger'].append([t,s,'开多' if d>0 else '开空',q,entry,fee,0,None,NAMES[st['kind']]])

def close_sim(st,t,s,px,reason,slip=SLIP):
    p=st['positions'].pop(s)
    q=p['qty']
    fill=px*(1- (1 if q>0 else -1)*slip)
    fee=abs(q)*fill*FEE
    pnl=q*(fill-p['entry'])-fee
    st['fees']+=fee;st['cash']+=pnl
    net=pnl-p['fee']+p['fund']
    st['closed']+=1;st['wins']+=int(net>0)
    st['losses']=st['losses']+1 if net<0 else 0
    if st['kind']!='base' and st['losses']>=3:
        st['rest']=t+12*HOUR;st['losses']=0
    st['cool'][s]=t+6*HOUR
    st['realized'].append([p['since'],t,s,q])
    st['ledger'].append([t,s,'平多' if q>0 else '平空',q,fill,fee,p['fund'],net,reason])

def funding(st,s,t,rate,px):
    p=st['positions'].get(s)
    if not p or p['since']>=t or p.get('fund_t',0)>=t:return
    delta=-p['qty']*rate*px
    p['fund_t']=t;p['fund']+=delta;st['cash']+=delta;st['funding']+=delta

def check_exit(st,p,ind,px,r):
    d=1 if p['qty']>0 else -1
    if st['kind']!='base' and not p['protected'] and ind['bar']>p['since'] and (ind['close']/p['entry']-1)*d>=p['dist']:
        newstop=step(p['entry']*(1+d*.0025),r['tick'],d>0)
        if (newstop-p['stop'])*d>0:
            p.update(stop=newstop,protected=True)
    if (px-p['stop'])*d<=0:return '移动保护' if p['protected'] else '止损'
    if (px-p['take'])*d>=0:return '止盈'
    if st['kind']=='range':
        if (px-ind['mid'])*d>=0:return '回归均值'
    elif (ind['fast']-ind['slow'])*d<=0:return '趋势反转'
    if st['kind']!='base' and ind['bar']-p['since']>=48*HOUR:return '持仓超时'
    return ''

def cycle(st,t,inds,prices,rules,slip=SLIP,allow=True):
    mark(st,t,prices)
    for s,p in list(st['positions'].items()):
        why=check_exit(st,p,inds[s],prices[s],rules[s])
        if why:close_sim(st,t,s,prices[s],why,slip)
    mark(st,t,prices)
    for s in SYMS:
        q,dist,desc=eligible(st,t,s,prices[s],inds[s],rules[s],slip)
        if q and allow:
            open_sim(st,t,s,prices[s],inds[s],rules[s],q,dist,slip)
            mark(st,t,prices)
            desc='管理持仓'
        st['status'][s]=desc if allow or not q else '暂停新开仓'

def intrabar(st,t,s,high,low,slip):
    p=st['positions'].get(s)
    if not p:return
    if (low<=p['stop'] if p['qty']>0 else high>=p['stop']):
        close_sim(st,t,s,p['stop'],'移动保护' if p['protected'] else '止损',slip)
    elif (high>=p['take'] if p['qty']>0 else low<=p['take']):
        close_sim(st,t,s,p['take'],'止盈',slip)

def finish(st,t,prices,slip=SLIP):
    for s in list(st['positions']):close_sim(st,t,s,prices[s],'期末模拟结算',slip)
    mark(st,t,prices,True)

