"""Offline checks only. Nothing is written to the active experiment."""
import copy,unittest,gzip,json
from unittest.mock import patch
from trial import *
from model import eligible,open_sim,close_sim,intrabar,check_exit
from public_data import Client

T=DAY*20000
R={s:dict(tick=.01,step=.01,minqty=.01,maxqty=50000,minimum=5) for s in SYMS}
I={s:dict(fast=101,slow=99,close=100,bar=T,h4=1,atr=.8,mid=99,base=1,breakout=1) for s in SYMS}
M={s:dict(price=100,ts=T,rate=.0001) for s in SYMS}
S=SYMS[0]
def one():
    st=create(T)
    advance(st,T,I,M,R)
    return st
class TestTrial(unittest.TestCase):
    def test_separate(self):
        st=one()
        a,b=st['accounts'].values()
        self.assertEqual(len(a['positions']),2);self.assertEqual(len(b['positions']),3)
        self.assertIsNot(a['positions'],b['positions'])
        self.assertEqual(st['end']-st['start'],15*DAY)
        advance(st,T+1000,I,M,R)
        self.assertEqual(len(st['accounts']['breakout']['ledger']),2)
    def test_minimum(self):
        for req in (20,50):
            self.assertEqual(sizing('breakout',50,100,I[S],dict(R[S],minimum=req))[0],0)
        self.assertEqual(sizing('base',50,450,I[S],R[S])[0],0)
        qty,dist=sizing('breakout',50,450,I[S],R[S])
        self.assertTrue(5<qty*450<=12.5)
        self.assertLessEqual(qty*450*(dist+2*FEE+2*SLIP),.2)
    def test_public(self):
        c=Client()
        for path in ('v1/order','v1/algoOrder','v3/account'):
            with self.assertRaises(ValueError):c.call(path)
        self.assertFalse(hasattr(c,'signed'))
    def test_late_and_stale(self):
        st=one()
        with self.assertRaises(ValueError):advance(st,T+35000,I,M,R)
        with self.assertRaises(ValueError):advance(st,st['end'],I,M,R)
        self.assertEqual(st['count'],1)
    def test_end(self):
        st=one()
        end_run(st,T+16*DAY,'到期')
        self.assertEqual(st['finished'],T+15*DAY)
        check=copy.deepcopy(st)
        end_run(st,T+17*DAY,'不应重复')
        self.assertEqual(st,check)
        for a in st['accounts'].values():
            self.assertFalse(a['positions'])
            self.assertAlmostEqual(sum(l[7] or 0 for l in a['ledger']),a['eq']-50)
    def test_funding_idempotent(self):
        st=one();data={S:[[T+1,.01,100]]}
        settle(st,data)
        a=st['accounts']['breakout'];cash=a['cash']
        settle(st,data)
        self.assertLess(a['funding'],0)
        self.assertEqual(a['cash'],cash)
    def test_late_rate(self):
        st=one();a=st['accounts']['breakout']
        close_sim(a,T+3,S,110,'测试')
        old=a['ledger'][-1][7]
        settle(st,{S:[[T+1,.01,100]]})
        self.assertLess(a['ledger'][-1][7],old)
        self.assertAlmostEqual(a['ledger'][-1][7],old+a['funding'])
    def test_loss_limit(self):
        a=account('breakout')
        mark(a,T,{})
        a['cash']=48.99;mark(a,T+1,{})
        self.assertTrue(a['brake'])
        mark(a,T+DAY,{})
        self.assertFalse(a['brake'])
    def test_long_short_guard(self):
        for d in [1,-1]:
            a=account('breakout')
            open_sim(a,T,S,100,I[S],R[S],.1*d,.02)
            p=a['positions'][S]
            check_exit(a,p,dict(I[S],bar=T+HOUR,close=100+3*d),100+3*d,R[S])
            self.assertTrue(p['protected'])
            self.assertGreater((p['stop']-p['entry'])*d,0)
            intrabar(a,T+HOUR+1,S,110,90,SLIP)
            self.assertEqual(a['ledger'][-1][-1],'移动保护')
    def test_guard_stale_entry(self):
        a=account('breakout')
        self.assertEqual(eligible(a,T+900000,S,100,I[S],R[S])[0],0)
        self.assertEqual(eligible(a,T,S,102,I[S],R[S])[0],0)
    def test_warmup(self):
        bars=[[T+j*HOUR,100,101,99,100] for j in range(WARM)]
        bars[-1]=[T+(WARM-1)*HOUR,100,110,99,109]
        z=indicators(bars)
        self.assertEqual(z['bar'],T+WARM*HOUR);self.assertEqual(z['breakout'],1)
        with self.assertRaises(ValueError):indicators(bars[:-1])
    def test_restart_gap(self):
        st=json.loads(js(one()))
        advance(st,T+200000,I,{s:dict(m,ts=T+200000) for s,m in M.items()},R)
        self.assertEqual(len(st['gaps']),1)
        self.assertEqual(st['count'],2)
    def test_lock(self):
        a=account('breakout')
        for i in range(3):
            open_sim(a,T+i*DAY,S,100,I[S],R[S],.1,.015)
            close_sim(a,T+i*DAY+1,S,97,'测试')
        self.assertEqual(a['rest'],T+2*DAY+1+12*HOUR)
    def test_recorded_choice(self):
        table=load(HOME/'study.json')
        self.assertEqual(PAIR[0],table['selected'])
        self.assertEqual(START,50)
if __name__=='__main__': unittest.main(verbosity=2)

