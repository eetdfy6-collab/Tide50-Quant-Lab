"""Offline unit and integration tests. No credentials or writes to an exchange."""
import sys,tempfile,copy,json,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from strategy import *
from market import APIError,Client,ms,DEMO,BASE
from app import Engine,ORIGINAL,read
from broker import Broker, Guard, verify_config

cfg=DEFAULTS.copy()
s=SYMS[0]
r=dict(tick=.01,step=.001,minqty=.001,maxqty=1000,minimum=5)
rules={key:r for key in SYMS}
T=DAY*20000
def sig(d=1,t=T):
    return dict(fast=100+d,slow=100,side=d,close=100,bar=t)

def sims(st,d=1,t=T):
    paper_step(st,cfg,t,{k:sig(d,t) for k in SYMS},{k:100 for k in SYMS},rules)

class Strategy(unittest.TestCase):
    def test_crossover(self):
        b=[[0,0,0,0,100]]*(WARM-1)
        self.assertEqual(signal(b+[[0]*4+[101]])['side'],1)
        self.assertEqual(signal(b+[[0]*4+[99]])['side'],-1)
        with self.assertRaises(ValueError): signal(b)
    def test_no_duplicate_or_reversal(self):
        st=state(1000)
        sims(st);sims(st)
        self.assertEqual(len(st['trades']),3)
        self.assertEqual(len(st['pos']),3)
        self.assertLessEqual(sum(p['q']*100 for p in st['pos'].values()),450)
        sims(st,-1,T+HOUR)
        self.assertNotIn(s,st['pos'])
        self.assertEqual(st['closed'],3)
        self.assertTrue(all(p['q']<0 for p in st['pos'].values()))
    def test_levels_and_loss(self):
        for d in (1,-1):
            st=state(1000)
            paper_open(st,cfg,s,T,sig(d),100,r,d)
            p=st['pos'][s]
            self.assertEqual(exit_reason(p,sig(d),p['stop']),'止损')
            self.assertEqual(exit_reason(p,sig(d),p['take']),'止盈')
            paper_close(st,cfg,s,T+HOUR,p['stop'],'止损')
            self.assertLess(st['wallet'],1000)
            self.assertAlmostEqual(1000+st['trades'][-1]['net'],st['wallet'])
    def test_limits(self):
        self.assertEqual(size(10,100,r,cfg),0)
        self.assertEqual(size(1e6,100,r,cfg),1.5)
        for key,v in [('notional_fraction',1),('max_positions',2.5),('fee_fraction',float('nan')),('poll_seconds',True)]:
            with self.assertRaises(ValueError):validate({**cfg,key:v})
    def test_daily_brake(self):
        st=state(1000);watch(st,cfg,T,1000);watch(st,cfg,T+1,980)
        sims(st)
        self.assertFalse(st['pos'])
        watch(st,cfg,T+DAY,1000)
        self.assertFalse(st['brake'])
    def test_pause_and_exit(self):
        st=state(1000);sims(st);st['paused']=True
        sims(st,-1,T+HOUR)
        self.assertFalse(st['pos'])
    def test_stale_signal(self):
        st=state(1000)
        for t,px in [(T+900000,100),(T-1,100),(T,102)]:
            self.assertFalse(candidate(st,cfg,s,sig(),t,px,r,1000)[0])
    def test_funding_once(self):
        for d in (1,-1):
            st=state(1000);paper_open(st,cfg,s,T,sig(d),100,r,d)
            for i in range(2):fund(st,s,T+100,.001,100)
            self.assertAlmostEqual(st['funding'],-d*.1)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            eng=Engine(Client(),cfg,Path(folder));sims(eng.st);eng.pause(True)
            new=Engine(Client(),cfg,Path(folder))
            self.assertEqual(eng.st,new.st)
    def test_replay_accounting(self):
        result=replay(read(ORIGINAL),cfg)
        self.assertFalse(result['pos'])
        self.assertEqual(len(result['curve']),2161)
        self.assertAlmostEqual(sum(r['net'] or 0 for r in result['trades']),result['wallet']-result['initial'])
        self.assertGreater(result['closed'],0)
    def test_sim_has_no_private_writes(self):
        api=Client()
        with self.assertRaises(RuntimeError):api.signed('v1/order','POST')
        with self.assertRaises(RuntimeError):api.call('v1/order',method='POST')
        self.assertEqual(Client('demo').base,DEMO)
        self.assertNotEqual(DEMO,BASE)
    def test_stale_market(self):
        rows=[dict(symbol=s,markPrice=100,lastFundingRate=0,nextFundingTime=1,time=ms()-60000) for s in SYMS]
        with patch.object(Client,'call',return_value=rows),self.assertRaises(RuntimeError):Client().marks()

class Exchange:
    def __init__(self):
        self.qty=0
        self.config=dict(canTrade=True,dualSidePosition=False,multiAssetsMargin=False)
        self.symbols=[dict(symbol=a,marginType='CROSSED',leverage=30) for a in SYMS]
        self.orders={}
        self.normal=[]
        self.market=[]
        self.fail=''
        self.mode='demo'
        self.key='test'
    def signed(self,path,method='GET',**p):
        pos=[dict(symbol=s,positionAmt=self.qty,positionSide='BOTH')] if self.qty else []
        if path=='v1/accountConfig':return self.config
        if path=='v1/symbolConfig':return self.symbols
        if path=='v3/account':return dict(positions=pos,assets=[dict(asset='USDT',walletBalance=1000,marginBalance=1000,availableBalance=990)])
        if path=='v1/openOrders':return self.normal
        if path=='v1/openAlgoOrders':return list(self.orders.values())
        if path=='v3/positionRisk':return pos
        if path=='v1/order':
            if method=='GET':
                if self.fail=='unknown':raise APIError(-2013)
                assert p['origClientOrderId']==self.last['clientOrderId']
                return self.last
            self.market.append(p)
            qty=float(p['quantity'])*(1 if p['side']=='BUY' else -1)
            closing=p.get('reduceOnly')=='true'
            if closing:assert self.qty and qty==-self.qty
            partial=not closing and self.fail=='partial'
            self.qty+=qty/2 if partial else qty
            self.last=dict(symbol=s,clientOrderId=p['newClientOrderId'],side=p['side'],status='EXPIRED' if partial else 'FILLED',
                           executedQty=str(abs(qty)),avgPrice='100.03')
            if not closing and self.fail in ['timeout','unknown']:raise APIError(503)
            return self.last
        if path=='v1/algoOrder':
            key=p['clientAlgoId']
            if method=='DELETE':
                self.orders.pop(key,None)
                return {'code':200}
            if self.fail==p['type']:raise APIError(-2021)
            assert 'quantity' not in p and 'reduceOnly' not in p and p['closePosition']=='true'
            self.orders[key]=dict(p,orderType=p['type'],closePosition=True,algoStatus='NEW')
            return self.orders[key]
        raise AssertionError(path)

class Transactions(unittest.TestCase):
    def setUp(self):
        self.api=Exchange();self.st=state(1000);self.checkpoints=[]
        self.b=Broker(self.api,self.st,cfg,lambda:self.checkpoints.append(copy.deepcopy(self.st)))
    def enter(self,q=1):
        self.b.enter(s,q,sig(1 if q>0 else -1),r)
    def test_account_mode(self):
        for k,v in [('canTrade',False),('multiAssetsMargin',True),('dualSidePosition',True)]:
            with self.assertRaises(Guard):verify_config(dict(self.api.config,**{k:v}),self.api.symbols)
        self.api.symbols[1]['leverage']=20
        with self.assertRaises(Guard):self.b.sync()
        self.api.symbols[1].update(leverage=30,marginType='ISOLATED')
        with self.assertRaises(Guard):self.b.sync()
    def test_foreign_position(self):
        self.api.qty=.5
        with self.assertRaises(Guard):self.b.sync()
        self.assertFalse(self.api.market)
    def test_foreign_order(self):
        self.api.normal=[{}]
        with self.assertRaises(Guard):self.b.sync()
        self.assertFalse(self.api.market)
    def test_guards_long_and_short(self):
        for q in [1,-1]:
            self.setUp();self.b.sync();self.enter(q);self.b.sync()
            self.assertTrue(self.checkpoints[1]['pending'])
            self.assertEqual(len(self.api.orders),2)
            for o in self.api.orders.values():
                self.assertEqual(o['side'],'SELL' if q>0 else 'BUY')
                self.assertEqual(o['workingType'],'MARK_PRICE')
                self.assertTrue(o['closePosition'])
            self.b.close(s,'manual')
            self.assertEqual(self.api.market[-1]['reduceOnly'],'true')
            self.assertFalse(self.api.qty or self.api.orders or self.st['pos'])
    def test_stop_executed(self):
        self.enter();self.api.qty=0
        del self.api.orders[self.st['pos'][s]['stop_id']]
        self.b.sync()
        self.assertFalse(self.st['pos'] or self.api.orders)
        self.assertEqual(len(self.api.market),1)
    def test_missing_stop(self):
        self.enter();self.api.orders.clear()
        with self.assertRaises(Guard):self.b.sync()
        self.assertEqual(self.api.qty,0)
        self.assertTrue(self.st['halt'])
    def test_timeout_resolves_once(self):
        self.api.fail='timeout';self.enter()
        self.assertEqual(len(self.api.market),1)
        self.assertFalse(self.st['pending'])
    def test_incomplete_then_emergency(self):
        for reason in ('partial','unknown','STOP_MARKET','TAKE_PROFIT_MARKET'):
            self.setUp();self.api.fail=reason
            with self.assertRaises(Guard):self.enter()
            self.assertEqual(self.api.qty,0)
            self.assertTrue(self.st['pending'] and self.st['halt'])
            self.assertEqual(self.api.market[-1]['reduceOnly'],'true')
            with self.assertRaises(Guard):self.b.sync()
            self.assertEqual(len(self.api.market),2)
    def test_crash_recovery_requires_review(self):
        self.st['pending']=dict(id='x')
        with self.assertRaises(Guard):self.b.sync()
        self.assertFalse(self.api.market)

if __name__=='__main__':unittest.main()

