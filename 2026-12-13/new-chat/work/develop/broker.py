"""Opt-in exchange execution. No keys are stored. Prefer a dedicated, empty account."""
import secrets
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
import time
from market import SYMS, HOUR, fmt, ms, positive, number, APIError
from strategy import levels, candidate, watch, exit_reason, note, logtrade, LEVERAGE

class Guard(RuntimeError):
    pass

def require(ok, message):
    if not ok: raise Guard(message)

def uid():
    return 'tf'+secrets.token_hex(12)

def verify_config(config, symbols):
    require(config['canTrade'] is True and config['dualSidePosition'] is False and
            config['multiAssetsMargin'] is False, '请使用可交易的单资产、单向持仓专用合约账户')
    by_symbol={r['symbol']:r for r in symbols}
    for s in SYMS:
        r=by_symbol.get(s,{})
        require(r.get('marginType')=='CROSSED' and int(r.get('leverage',0))==LEVERAGE,
                s+' 必须预设为全仓 30 倍，程序不会自动改账户设置')

def positions(rows):
    result={}
    for r in rows:
        qty=number(r['positionAmt'])
        if qty:
            s=r['symbol']
            require(s in SYMS and s not in result and r['positionSide']=='BOTH','发现其他持仓，请在交易所核对')
            result[s]=qty
    return result

def protection(order,s,p,kind):
    tag,price=('stop_id','stop') if kind=='STOP_MARKET' else ('take_id','take')
    return (order.get('clientAlgoId')==p[tag] and order.get('symbol')==s and
        order.get('orderType')==kind and order.get('side')==('SELL' if p['q']>0 else 'BUY')
        and order.get('positionSide')=='BOTH' and order.get('closePosition') is True
        and order.get('workingType')=='MARK_PRICE' and order.get('algoStatus')=='NEW'
        and D(str(order['triggerPrice']))==D(fmt(p[price])))

class Broker:
    def __init__(self,api,st,cfg,save):
        self.api,self.st,self.cfg,self.save=api,st,cfg,save

    def request(self,path,method='GET',**params):
        return self.api.signed(path,method,**params)

    def lock(self,msg):
        self.st['halt']=msg
        note(self.st,ms(),msg)
        self.save()
        raise Guard(msg)

    def inspect(self):
        paths=['v1/accountConfig','v1/symbolConfig','v3/account','v1/openOrders','v1/openAlgoOrders']
        with ThreadPoolExecutor(max_workers=5) as pool:
            config,syms,account,orders,algos=pool.map(self.request,paths)
        verify_config(config,syms)
        require(isinstance(orders,list) and not orders,'发现未完成的普通委托，请人工核对')
        require(isinstance(algos,list),'无法确认保护单')
        asset=next(a for a in account['assets'] if a['asset']=='USDT')
        return asset,positions(account['positions']),{a['clientAlgoId']:a for a in algos}

    def cancel(self,key):
        try:
            self.request('v1/algoOrder','DELETE',clientAlgoId=key)
        except APIError as exc:
            if exc.code not in (-2011,-2013): raise
            require(not any(a['clientAlgoId']==key for a in self.request('v1/openAlgoOrders')),
                    '保护单撤销状态不明')

    def sync(self):
        st=self.st
        require(not st['pending'] and not st['halt'],'存在待核对委托或安全锁定，请先在币安核对')
        asset,actual,orders=self.inspect()
        require(set(actual)<=set(st['pos']),'发现非本程序持仓，已禁止开仓')
        owned={p[k] for p in st['pos'].values() for k in ('stop_id','take_id')}
        require(not (set(orders)-owned),'发现其他条件单，请使用独立账户')
        for s,p in list(st['pos'].items()):
            if s not in actual:
                # Confirm flat with a second source before removing a remaining sibling order.
                check=positions(self.request('v3/positionRisk',symbol=s))
                require(not check,'仓位更新中，等待下一次核对')
                for key in (p['stop_id'],p['take_id']):
                    if key in orders: self.cancel(key)
                del st['pos'][s]
                st['cool'][s]=ms()+6*HOUR
                logtrade(st,ms(),s,'已平仓',p['q'],None,reason='交易所持仓归零，成交价与损益见币安账单')
                self.save()
                continue
            require(actual[s]==p['q'],'仓位数量与本地不符，请在币安核对，暂停自动交易')
            if not all(protection(orders.get(p[k],{}),s,p,kind) for k,kind in
                       [('stop_id','STOP_MARKET'),('take_id','TAKE_PROFIT_MARKET')]):
                self.emergency(s,p['q'],'交易所保护单缺失或被修改')
        st['wallet']=number(asset['walletBalance'])
        eq=positive(asset['marginBalance'])
        if not st['initial']:
            st.update(initial=eq,peak=eq,start=eq)
        watch(st,self.cfg,ms(),eq)
        self.save()
        return eq, number(asset['availableBalance'])

    def market(self,s,q,closing,client_id):
        args=dict(symbol=s,type='MARKET',quantity=fmt(abs(q)),side='BUY' if q>0 else 'SELL',
                  positionSide='BOTH',newClientOrderId=client_id,newOrderRespType='RESULT')
        if closing: args['reduceOnly']='true'
        try:
            res=self.request('v1/order','POST',**args)
        except Exception:
            # Query using the original id. NEVER retry the write, even if a lookup fails.
            res=self.request('v1/order',symbol=s,origClientOrderId=client_id)
        require(res.get('clientOrderId')==client_id and res.get('symbol')==s and
                res.get('side')==args['side'] and res.get('status')=='FILLED' and
                D(res['executedQty'])==D(args['quantity']), '市价单未确认完全成交')
        return positive(res['avgPrice'])

    def emergency(self,s,q,why):
        st=self.st
        outcome='未确认平仓，请立即核对交易所仓位和委托'
        try:
            actual=positions(self.request('v3/positionRisk',symbol=s)).get(s,0)
            if actual*q>0 and abs(actual)<=abs(q):
                cid=uid()
                st['pending']=dict(symbol=s,action='应急减仓',id=cid,previous=st['pending'])
                self.save()
                fill=self.market(s,-actual,True,cid)
                logtrade(st,ms(),s,'紧急平仓',actual,fill,reason=why)
                outcome='已收到只减仓成交回执，请在币安复核剩余条件单'
        except Exception:
            pass
        self.lock(s+' '+why+'。'+outcome)

    def enter(self,s,q,sig,r):
        st=self.st
        require(not (st['pending'] or st['halt'] or st['paused'] or st['brake'] or s in st['pos']),
                '开仓前状态检查失败')
        cid=uid()
        p=dict(q=q,since=ms(),stop_id=uid(),take_id=uid())
        st['last'][s]=sig['bar']
        st['pending']=dict(symbol=s,action='开仓',id=cid,plan=p)
        self.save()
        try:
            fill=self.market(s,q,False,cid)
            stop,take=levels(fill,1 if q>0 else -1,r,self.cfg)
            p.update(entry=fill,stop=stop,take=take)
            for kind,k,price in (('STOP_MARKET','stop_id',stop),('TAKE_PROFIT_MARKET','take_id',take)):
                res=self.request('v1/algoOrder','POST',symbol=s,algoType='CONDITIONAL',
                    side='SELL' if q>0 else 'BUY',type=kind,triggerPrice=fmt(price),
                    workingType='MARK_PRICE',closePosition='true',positionSide='BOTH',clientAlgoId=p[k])
                require(protection(res,s,p,kind),'保护单回执异常')
            st['pos'][s]=p
            logtrade(st,ms(),s,'开多' if q>0 else '开空',q,fill,reason='已收到两张交易所保护单回执')
            st['pending']=None
            self.save()
        except Exception:
            self.emergency(s,q,'开仓或保护单未确认')

    def close(self,s,why):
        st=self.st
        p=st['pos'][s]
        cid=uid()
        st['pending']=dict(symbol=s,action='平仓',id=cid)
        self.save()
        try:
            fill=self.market(s,-p['q'],True,cid)
            require(not positions(self.request('v3/positionRisk',symbol=s)),'平仓未确认')
            for k in ('stop_id','take_id'): self.cancel(p[k])
            logtrade(st,ms(),s,'平多' if p['q']>0 else '平空',p['q'],fill,reason=why)
            st['cool'][s]=ms()+6*HOUR
            del st['pos'][s]
            st['pending']=None
            self.save()
        except Exception:
            self.lock(s+' 平仓或撤销条件单状态待核对，请立即查看币安')

    def cycle(self,sigs,marks,rules,stopping):
        eq,free=self.sync()
        st=self.st
        # Address exits before considering any new risk. Re-read state after a fill.
        for s in sorted(marks,key=lambda symbol:symbol not in st['pos']):
            m=marks[s]
            if stopping.is_set(): return
            now=ms()
            require(abs(now-m['ts'])<=30000 and 0<=now-sigs[s]['bar']<HOUR,'行情已过时，等待刷新')
            px=m['price']
            if s in st['pos']:
                why=exit_reason(st['pos'][s],sigs[s],px)
                if why:
                    self.close(s,why)
                    return
            else:
                q,_=candidate(st,self.cfg,s,sigs[s],now,px,rules[s],eq)
                if not q or free<abs(q)*px/LEVERAGE*1.2: continue
                book=self.api.call('v1/ticker/bookTicker',dict(symbol=s))
                bid,ask=positive(book['bidPrice']),positive(book['askPrice'])
                if not (bid<=ask and ask/bid<1.002 and max(abs(bid/px-1),abs(ask/px-1))<0.005):
                    continue
                if abs(ms()-int(book['time']))>15000 or abs(ms()-m['ts'])>30000: continue
                # Size against the higher of offer and mark, with a small execution buffer.
                q,_=candidate(st,self.cfg,s,sigs[s],ms(),max(px,ask)*1.001,rules[s],eq)
                if q and not stopping.is_set():
                    self.enter(s,q,sigs[s],rules[s])
                    return  # Re-sync account before any further action.

