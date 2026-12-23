// BTC perpetual paper-only DCA. No order routes or exchange account keys.
export const GRID_RUN='tide-grid-btc-200-20261220-v1';
export const GRID_END=1798489789485;
export const policy=Object.freeze({symbol:'BTC-USDT-SWAP',capital:200,margin:'cross',leverage:30,
  first:.5,multiplier:1.01,maxAdds:20,step:.002,tp:.008,sl:.046,fee:.0005,slip:.0006,
  direction:'auto-one-way',signal:'EMA20-recross',addTrigger:'grid-recross',exitOnTrendFlip:true,recheck:900000});
const P=policy;
const valid=x=>Number.isFinite(x)&&x>0;
const near=(a,b)=>Math.abs(a-b)<1e-7;
export function ensure(condition,msg='网格账本校验失败'){if(!condition)throw Error(msg)}
export function trendGrid(rows){return gridSignal(rows).side}
export function gridSignal(rows){
 ensure(rows.length===100,'小时数据不足');
 let ema=rows[0][4],past=0;
 for(let i=0;i<100;i++){
  const [time,open,hi,lo,close]=rows[i];
  ensure([open,hi,lo,close].every(valid)&&hi>=Math.max(open,close)&&lo<=Math.min(open,close)
   &&time===rows[0][0]+3600000*i,'小时数据不连续');
  ema+=(close-ema)*2/21;
  if(i===96)past=ema;
 }
 const close=rows.at(-1)[4];
 return {ema,candle:Math.sign(close-rows.at(-1)[1]),side:close>ema&&ema>past?1:close<ema&&ema<past?-1:0};
}
export function createGrid(start,end=GRID_END,cost=1){
 ensure(Number.isSafeInteger(start)&&start<end&&[1,2].includes(cost),'模拟区间无效');
 return {version:GRID_RUN,mode:'paper',venue:'OKX',policy:{...P},cost,start,end,last:start-1,
  complete:false,count:0,issues:0,missed:0,gaps:[],status:'等待行情',message:'',price:null,
  cash:P.capital,eq:P.capital,high:P.capital,dd:0,fees:0,funding:0,closed:0,wins:0,
  position:null,ledger:[],settlements:[],processedRates:[],lastRate:0,nextEntry:start,side:0};
}
function mark(g,price){
 const p=g.position;
 g.eq=g.cash+(p?p.qty*(price-p.avg):0);
 ensure(Number.isFinite(g.eq));
 g.high=Math.max(g.high,g.eq);
 g.dd=Math.max(g.dd,1-g.eq/g.high);
}
function enter(g,side){
 const p=g.position, j=p?.layers||0;
 ensure([1,-1].includes(side)&&(!p||p.side===side)&&j<=P.maxAdds);
 const margin=P.first*P.multiplier**j,notional=margin*P.leverage,fee=notional*P.fee*g.cost;
 const price=g.price*(1+side*P.slip*g.cost),qty=side*notional/price;
 const available=g.eq-(p?.margin||0);
 if(available<margin+fee+Math.abs(qty*(price-g.price))){g.status='可用保证金不足';return}
 const anchor=p?.anchor??g.price;
 const combined=(p?.qty||0)+qty,total=(p?.notional||0)+notional,avg=total/Math.abs(combined);
 g.position={side,layers:j+1,since:p?.since??g.last,anchor,qty:combined,avg,
  margin:(p?.margin||0)+margin,notional:total,fees:(p?.fees||0)+fee,funding:p?.funding||0,
  next:j<P.maxAdds?anchor*(1-side*(j+1)*P.step):null,
  take:avg*(1+side*P.tp),stop:anchor*(1-side*P.sl)};
 g.cash-=fee;g.fees+=fee;
 g.ledger.push({t:g.last,group:g.closed+1,action:(j?'补':'开')+(side>0?'多':'空'),layer:j+1,
   price,mark:g.price,qty,fee,net:null,margin,notional,reason:j?'触格后回穿':'顺势穿回小时均线'});
 g.status=j?'已补 '+j+' 次':'首单已开';
}
function exit(g,t,reason){
 const p=g.position,price=g.price*(1-p.side*P.slip*g.cost);
 const fee=Math.abs(p.qty)*price*P.fee*g.cost;
 const pnl=p.qty*(price-p.avg)-fee,net=pnl-p.fees+p.funding;
 g.fees+=fee;g.cash+=pnl;g.closed++;g.wins+=Number(net>0);
 g.ledger.push({t,group:g.closed,action:p.side>0?'平多':'平空',layer:p.layers,price,mark:g.price,qty:p.qty,
  fee,funding:p.funding,net,margin:p.margin,notional:p.notional,reason});
 g.position=null;
 g.nextEntry=(Math.floor(t/P.recheck)+1)*P.recheck;
 g.status=reason;
}
// Reconstruct only the quantity held immediately before the settlement time.
// A late publication also updates a basket already closed in the meantime.
function settle(g,r){
 if(g.processedRates.includes(r.t)||r.t<=g.start||r.t>=g.end)return;
 ensure(Number.isSafeInteger(r.t)&&valid(r.price)&&Number.isFinite(r.rate),'资金费数据无效');
 let q=0,n=0;
 for(const z of g.ledger){
  if(z.t>=r.t)break;
  if(z.net===null){q+=z.qty;n=z.group}else{q=0;n=0}
 }
 g.lastRate=Math.max(r.t,g.lastRate);g.processedRates.push(r.t);
 if(!q)return;
 const delta=-q*r.rate*r.price;
 if(n===g.closed+1&&g.position)g.position.funding+=delta;
 else{
  const z=g.ledger.find(x=>x.group===n&&x.net!==null);
  ensure(z,'缺少资金费对应平仓');
  g.wins+=Number(z.net+delta>0)-Number(z.net>0);
  z.funding+=delta;z.net+=delta;
 }
 g.cash+=delta;g.funding+=delta;g.settlements.push({...r,group:n,qty:q,delta});
}
export function tickGrid(g,{t,price,side,ema,candle,rates=[],allow=true}){
 ensure(g.version===GRID_RUN&&g.mode==='paper'&&!g.complete&&Number.isSafeInteger(t)&&t>g.last&&t<g.end&&valid(price)&&[-1,0,1].includes(side),'网格行情或时间异常');
 if(g.count&&t-g.last>150000){g.missed+=t-g.last-60000;g.gaps.push([g.last,t]);if(g.gaps.length>50)g.gaps.shift()}
 const previous=t-g.last<=150000?g.price:null;
 g.last=t;g.count++;g.price=price;g.side=side;
 for(const r of rates.slice().sort((a,b)=>a.t-b.t))if(r.t<=t)settle(g,r);
 mark(g,price);
 const p=g.position;
 if(p){
  const d=p.side;
  if(d*(price-p.stop)<=0||g.eq<=0)exit(g,t,'整轮止损');
  else if(d*(price-p.take)>=0)exit(g,t,'整轮止盈');
  else if(side===-d)exit(g,t,'小时趋势反向');
  else if(!allow)g.status='仅管理止盈止损';
  else if(p.next===null)g.status='补仓已满';
  else if(previous&&d*(previous-p.next)<=0&&d*(price-p.next)>0&&d*(price-p.next)<P.step*p.anchor)enter(g,d);
  else g.status=d*(price-p.next)<=0?'触格，等待回穿':'等待网格触发';
 }else if(!allow)g.status='等待完整行情';
 else if(t<g.nextEntry)g.status='等待下个 15 分钟时点';
 else if(!side)g.status='等待小时趋势一致';
 else if(candle!==side)g.status='等待小时收盘方向一致';
 else if(!valid(ema)||!previous||side*(previous-ema)>0||side*(price-ema)<=0||side*(price/ema-1)>P.step)g.status='等待价格顺势穿回小时均线';
 else enter(g,side);
 mark(g,price);
}
export function endGrid(g,t,reason='到期模拟结算'){
 if(g.complete)return;
 t=Math.min(g.end,t);
 ensure(t>=g.last&&g.count>0);
 if(g.position)exit(g,t,reason);
 mark(g,g.price);g.complete=true;g.finished=t;g.status=g.reason=reason;
 if(t-g.last>150000){g.gaps.push([g.last,t]);g.missed+=t-g.last-60000}
}
export function checkGrid(g){
 ensure(g.version===GRID_RUN&&g.mode==='paper'&&g.venue==='OKX'&&Object.entries(P).every(([k,v])=>g.policy[k]===v));
 ensure(g.count>0&&g.start<=g.last&&g.last<g.end&&valid(g.price)&&(!g.complete||(!g.position&&g.finished>=g.last&&g.finished<=g.end)));
 let closed=0,wins=0,fees=0,net=0,j=0,qty=0,sum=0,paid=0,last=g.start-1,funding=0,anchor=0,since=0;
 const book=new Map();
 for(const r of g.settlements){book.set(r.group,(book.get(r.group)||0)+r.delta);funding+=r.delta}
 for(const z of g.ledger){
  const d=Math.sign(z.qty);
  ensure(z.t>=last&&z.t<=(g.finished??g.last)&&z.group===closed+1&&valid(z.price)&&valid(z.mark)&&Math.abs(d)===1);
  last=z.t;fees+=z.fee;
  ensure(near(z.fee,Math.abs(z.qty)*z.price*P.fee*g.cost));
  ensure(near(z.price,z.mark*(1+d*(z.net===null?1:-1)*P.slip*g.cost)));
  if(z.net===null){
   if(!j){anchor=z.mark;since=z.t}
   ensure((!j||d===Math.sign(qty))&&z.layer===j+1&&j<=P.maxAdds&&near(z.margin,P.first*P.multiplier**j));
   ensure(near(z.notional,z.margin*P.leverage)&&near(Math.abs(z.qty)*z.price,z.notional));
   if(j){const adverse=d*(1-z.mark/anchor);ensure(adverse>=(j-1)*P.step-1e-12&&adverse<j*P.step+1e-12)}
   qty+=z.qty;sum+=z.notional;paid+=z.fee;j++;
  }else{
   ensure(j>0&&z.layer===j&&near(z.qty,qty)&&near(z.funding,book.get(z.group)||0));
   ensure(near(z.net,qty*z.price-d*sum-paid-z.fee+z.funding));
   net+=z.net;wins+=Number(z.net>0);closed++;j=qty=sum=paid=0;
  }
 }
 const p=g.position;
 ensure(closed===g.closed&&wins===g.wins&&near(fees,g.fees)&&near(funding,g.funding)&&!!p===!!j);
 if(p){
  ensure(p.side===Math.sign(qty)&&near(p.qty,qty)&&p.layers===j&&near(p.notional,sum)&&near(p.margin,sum/P.leverage)&&near(p.avg,sum/Math.abs(qty)));
  ensure(near(p.fees,paid)&&near(p.funding,book.get(closed+1)||0)&&p.anchor===anchor&&p.since===since);
  ensure(near(p.take,p.avg*(1+p.side*P.tp))&&near(p.stop,anchor*(1-p.side*P.sl)));
  ensure(j>P.maxAdds?p.next===null:near(p.next,anchor*(1-p.side*j*P.step)));
 }
 ensure(near(g.cash,P.capital+net-paid+(p?.funding||0))&&near(g.eq,g.cash+(p?qty*(g.price-p.avg):0)));
 return true;
}
