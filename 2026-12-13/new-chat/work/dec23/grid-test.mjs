// Offline tests only. No connection to Worker or exchange.
import assert from 'node:assert/strict';
import {createGrid, tickGrid, endGrid, checkGrid, gridSignal, trendGrid, policy as p, GRID_END} from '../../outputs/Tide50Cloud/grid.mjs';
const t0=Date.parse('2026-12-20T00:00:00+08:00'), m=60000, h=60*m;
const near=(a,b,tol=1e-8)=>assert(Number.isFinite(a)&&Math.abs(a-b)<tol,a+' != '+b);
const fresh=(cost=1)=>createGrid(t0,GRID_END,cost);
const tick=(g,price,side,params={})=>{
  const t=g.count?g.last+m:t0;
  tickGrid(g,{t,price,side,candle:side,ema:50000,rates:[],allow:true,...params});
  assert(checkGrid(g));
};
function open(d,cost=1) {
  const g=fresh(cost);
  tick(g,50000-d*15,d);
  assert(!g.position);
  tick(g,50000+d*25,d);
  assert.equal(g.position.layers,1);
  assert.equal(g.position.side,d);
  assert.equal(g.position.margin,.5);
  assert.equal(g.position.notional,15);
  assert.equal(g.ledger.length,1);
  near(g.position.avg,g.price*(1+d*.0006*cost));
  near(g.cash,200-.0075*cost);
  return g;
}
function full(d,cost=1){
  const g=open(d,cost), anchor=g.position.anchor;
  let sum=.5,qty=d*15/(anchor*(1+d*.0006*cost));
  for(let i=1;i<=20;i++){
    const level=anchor*(1-d*i*.002);
    near(g.position.next,level);
    tick(g,level,d);
    assert.equal(g.position.layers,i); // touching alone never fills.
    tick(g,level-d*4,d);
    assert.equal(g.position.layers,i);
    tick(g,level+d*1,d);
    const row=g.ledger.at(-1), margin=.5*1.01**i;
    assert.equal(g.position.layers,i+1);
    assert.equal(g.ledger.length,i+1);
    assert.equal(row.action,d===1?'补多':'补空');
    near(row.margin,margin);
    near(row.notional,margin*30);
    near(row.fee,margin*30*.0005*cost);
    sum+=margin;
    qty+=d*(margin*30)/((level+d)*(1+d*.0006*cost));
    near(g.position.qty,qty);
    near(g.position.avg,sum*30/Math.abs(qty));
    near(g.position.take,g.position.avg*(1+d*.008));
    near(g.position.stop,anchor*(1-d*.046));
  }
  assert.equal(g.position.next,null);
  near(g.position.margin,11.619597017372325);
  near(g.position.notional,348.58791052116976);
  tick(g,anchor*(1-d*.042),d);
  tick(g,anchor*(1-d*.0418),d);
  assert.equal(g.position.layers,21);
  assert.equal(g.ledger.length,21);
  assert.equal(g.position.side,d);
  return g;
}
function expected(g,price){
  const b=g.position;
  const fill=price*(1-b.side*.0006*g.cost);
  return g.ledger.filter(z=>z.group===g.closed+1).reduce((n,z)=>n+z.qty*(fill-z.price)-z.fee,0)
    +b.funding-Math.abs(b.qty)*fill*.0005*g.cost;
}
function settled(g,reason,net){
  assert.equal(g.position,null);
  assert.equal(g.ledger.at(-1).reason,reason);
  near(g.ledger.at(-1).net,net);
  near(g.eq,g.cash);
  near(g.eq,200+g.ledger.reduce((n,z)=>n+(z.net??0),0));
  assert.equal(g.closed,g.ledger.filter(z=>z.net!==null).length);
  assert.equal(g.wins,g.ledger.filter(z=>z.net>0).length);
  assert(checkGrid(g));
}
assert.deepEqual([p.capital,p.leverage,p.margin,p.first,p.maxAdds,p.multiplier,p.step,p.sl,p.tp],[200,30,'cross',.5,20,1.01,.002,.046,.008]);
assert.equal(GRID_END,Date.parse('2026-12-29T04:29:49.485+08:00'));
for(const d of [1,-1,0]){
  const rows=Array.from({length:100},(_,i)=>[t0+i*h,...Array(4).fill(50000+d*i)]);
  assert.equal(gridSignal(rows).side,d);
  assert.equal(trendGrid(rows),d);
  assert.throws(()=>gridSignal(rows.slice(1)));
  rows[8][0]++;
  assert.throws(()=>gridSignal(rows));
}
for(const d of [1,-1]){
  const idle=fresh();
  tick(idle,50000+d*10,d);
  tick(idle,50000+d*20,d);
  tick(idle,50000-d*10,d);
  tick(idle,50000+d*125,d); // too far past EMA
  tick(idle,50000-d*10,d);
  tick(idle,50000+d*10,d,{allow:false});
  tick(idle,50000-d*10,d);
  tick(idle,50000+d*10,d,{t:idle.last+3*m}); // stale previous mark
  assert.equal(idle.gaps.length,1);
  assert.equal(idle.missed,2*m);
  assert.equal(idle.ledger.length,0);
  for(const cost of [1,2]){
    const g=full(d,cost), stop=g.position.stop, profit=g.position.take;
    const gap=structuredClone(g), tp=structuredClone(g);
    const loss=expected(g,stop);
    tick(g,stop,d);
    settled(g,'整轮止损',loss);
    const jump=stop-d*900, more=expected(gap,jump);
    tick(gap,jump,d,{allow:false});
    settled(gap,'整轮止损',more);
    assert(more<loss);
    const win=expected(tp,profit);
    tick(tp,profit,d);
    settled(tp,'整轮止盈',win);
    assert(win>0);
    console.log(d>0?'long':'short','cost',cost,'21-layer near-grid stop',loss.toFixed(5),'gap stop',more.toFixed(5),'TP',win.toFixed(5));
  }
  {
    const g=open(d),n=g.position.next;
    tick(g,n-d*400,d); // jump over several grids
    assert.equal(g.position.layers,1);
    tick(g,n-d*200,d);
    assert.equal(g.position.layers,1);
    tick(g,n+d*2,d);
    assert.equal(g.position.layers,2);
    tick(g,g.position.next,d);
    tick(g,g.position.next+d*3,d,{allow:false});
    assert.equal(g.position.layers,2);
  }
  {
    const g=open(d),reference=g.price;
    const loss=expected(g,reference);
    tick(g,reference,-d);
    settled(g,'小时趋势反向',loss);
    assert.equal(g.ledger.length,2);
    tick(g,50000-d*10,-d);
    assert(!g.position);
    while(g.last<t0+14*m)tick(g,50000+d*10,-d);
    tick(g,50000-d*10,-d);
    assert.equal(g.position.side,-d);
    assert(g.ledger[1].t<g.ledger[2].t&&g.ledger[2].group===2);
    const net=expected(g,g.price);
    endGrid(g,GRID_END+10);
    settled(g,'到期模拟结算',net);
    const copy=structuredClone(g);
    endGrid(g,GRID_END+20);
    assert.deepEqual(g,copy);
    assert.equal(g.finished,GRID_END);
    assert.throws(()=>tickGrid(g,{t:g.last+1,price:50000,side:d}));
  }
  {
    const g=open(d), qty=g.position.qty;
    const r={t:g.last+m,price:g.price,rate:.0001};
    tick(g,g.position.next,d);
    tick(g,g.position.next+d*2,d);
    assert.equal(g.position.layers,2);
    tick(g,g.price,d,{rates:[r,r]});
    near(g.funding,-qty*r.price*r.rate);
    assert.equal(g.settlements.length,1);
    near(g.settlements[0].qty,qty);
    const s={t:g.last+m,price:g.price,rate:.0002};
    const amount=g.funding-g.position.qty*s.price*s.rate;
    const price=g.position.take, win=expected(g,price);
    tick(g,price,d);
    settled(g,'整轮止盈',win);
    const money=g.eq;
    tick(g,price,d,{rates:[s,r,s]});
    assert.equal(g.settlements.length,2);
    near(g.funding,amount);
    near(g.eq,money-g.settlements[1].qty*s.price*s.rate);
    near(g.ledger.at(-1).funding,amount);
    settled(g,'整轮止盈',win-g.settlements[1].qty*s.price*s.rate);
  }
  {
    const g=open(d), price=g.price;
    const atEntry={t:g.last,price,rate:.0005};
    tick(g,price,d,{rates:[atEntry]});
    near(g.funding,0);
    const r={t:g.last+m,price,rate:d*.03};
    tick(g,g.position.take,d);
    assert.equal(g.wins,1);
    tick(g,g.price,d,{rates:[r]});
    assert.equal(g.wins,0);
  }
}
for(const options of [{price:NaN},{price:-1},{price:0},{price:Infinity},{side:2},{side:null},{t:GRID_END},{t:t0+1.5},{t:t0-1}]){
  const g=fresh(), was=structuredClone(g);
  assert.throws(()=>tickGrid(g,{t:t0,side:1,price:50000,...options}));
  assert.deepEqual(g,was);
}
assert.throws(()=>createGrid(1,1));
assert.throws(()=>createGrid(1,2,0));
const sample=open(1);
for(const mutate of [g=>g.position.side=-1,g=>g.cash++,g=>g.position.layers=22,g=>g.ledger[0].qty*=-1,g=>g.policy.maxAdds=21]){
  const g=structuredClone(sample);
  mutate(g);assert.throws(()=>checkGrid(g));
}
assert.throws(()=>tickGrid(sample,{t:sample.last,price:50000,side:1}));
console.log('PASS policy, trends, EMA re-cross, both sides, 21 layers, exact margins, no catch-up, gap and stop, one-way reversal, funding, expiry, invalid inputs and ledger checks');
// Upstream funding rows are usually chronological, test delayed delivery across polls independently.
const late=open(1), old={t:t0+8*h,price:50000,rate:.0001}, recent={t:t0+16*h,price:50000,rate:.0002};
tick(late,late.price,1,{t:t0+16*h+m,rates:[recent]});
tick(late,late.price,1,{rates:[old,recent]});
assert.equal(late.settlements.length,2,'missing earlier funding published after later funding across polls');
near(late.funding,-late.position.qty*50000*.0003);
console.log('PASS cross-poll out-of-order settlements');

