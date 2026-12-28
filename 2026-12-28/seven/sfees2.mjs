// A single, independently funded paper portfolio. Never submits an exchange order.
import {offersAt} from '../combined/reference/candidate.mjs';
export const H=3600000,M=60000,SPAN=15*M,DAY=24*H,LIFE=15*DAY;
export const RUN='tide100-pull-v1',LEVERAGE=100,F=.0005*2,SL=.0006*2;
export const pairs=Object.freeze(['BTCUSDT','ETHUSDT']);
export const policy=Object.freeze({initial:50,leverage:LEVERAGE,share:.05,margin:'cross',maxPositions:2,mode:'one-way',strategy:'pull',fee:F,slippage:SL,hold:12*H,life:LIFE});
export function ok(c,message='Invalid paper ledger'){if(!c)throw Error(message)}
const closeTo=(x,y)=>Number.isFinite(x)&&Number.isFinite(y)&&Math.abs(x-y)<1e-6;
// Existing simulation only. Keep all recorded trades, the run key, balance and original expiry.
export function migratePaper(d,t){
 if(d.policy?.leverage!==30)return false;
 ok(d.mode==='paper'&&d.version===RUN&&d.venue==='OKX'&&!d.leverageChange&&d.policy.strategy==='pull');
 ok(Number.isSafeInteger(d.entries)&&d.entries>=0&&Number.isFinite(t)&&t>=d.last);
 d.leverageChange={from:30,to:LEVERAGE,through:d.entries,at:t};
 d.policy={...d.policy,leverage:LEVERAGE};
 note(d,t,'独立模拟 · 后续新仓调整为 100 倍');
 return true;
}
function leverageFor(d,n){
 return d.leverageChange&&n<=d.leverageChange.through?d.leverageChange.from:LEVERAGE;
}
export function create(t,span=LIFE){
 return {version:RUN,mode:'paper',venue:'OKX',policy:{...policy},span,start:t,end:t+span,last:t,count:0,complete:false,
  cash:50,eq:50,peak:50,low:50,dd:0,fees:0,funding:0,realized:0,closed:0,wins:0,entries:0,positions:{},ledger:[],settlements:[],
  quotes:{},used:{},queue:{},waiting:{},status:{},events:[],curve:[],issues:0,failures:0,message:'',gaps:0,missed:0,signalClose:null,
  volume:{requests:0,candidates:0,valid:0,expired:0,limited:0,blocked:0},fundLast:{},reasons:{},fallback:0};
}
export function note(d,t,what){d.events.unshift([t,what]);d.events.length=Math.min(d.events.length,45)}
export function mark(d,t){
 let eq=d.cash,need=0;
 for(const [s,p] of Object.entries(d.positions)){
  const v=d.quotes[s].price;
  eq+=p.q*(v-p.entry);
  need+=Math.abs(p.q)*v*(.004+F);
 }
 ok(Number.isFinite(eq));d.eq=eq;d.peak=Math.max(d.peak,eq);d.low=Math.min(d.low,eq);
 d.dd=Math.max(d.dd,1-eq/d.peak);
 if(d.obs){
  const a=d.obs,ps=Object.values(d.positions);
  if(t<d.firstEnd)a.firstLow=Math.min(a.firstLow,eq);
  if(ps.length>0){
   const total=ps.reduce((n,b)=>n+Math.abs(b.q)*d.quotes[b.s].price,0);
   const side=ps.reduce((n,b)=>n+b.q*d.quotes[b.s].price,0);
   const same=ps.length>1&&ps[0].d===ps[1].d;
   if(same)a.same=true;
   for(const j of [.01,.03,.05,.10]){
     const lost=j*Math.abs(side);
     const needShock=(total-j*Math.abs(side))*(.004+F);
     const hit=100*lost/eq, gap=Math.max(0,lost+needShock-eq);
     let b=a[j]??={maxPct:0,worstGap:0,lowReserve:Infinity};
     b.maxPct=Math.max(b.maxPct,hit);b.worstGap=Math.max(b.worstGap,gap);b.lowReserve=Math.min(b.lowReserve,eq-lost-needShock);
   }
  }
 }
 return {eq,need};
}
function fillExit(p,px){
 const fill=px*(1-p.d*SL),fee=Math.abs(p.q)*fill*F;
 const pnl=p.q*(fill-p.entry)-fee;
 return {fill,fee,pnl,net:pnl-p.fee+p.fund};
}
function exit(d,s,t,reason){
 const p=d.positions[s],q=d.quotes[s],v=fillExit(p,q.trade||q.price);
 if(reason==='主动止盈'||reason==='提前止盈')ok(v.net>=p.goal);
 if(!q.trade)d.fallback++;
 d.cash+=v.pnl;d.fees+=v.fee;d.realized+=v.net;d.closed++;d.wins+=+(v.net>0);
 d.ledger.push({n:p.n,t,s,action:p.d>0?'平多':'平空',q:p.q,fill:v.fill,fee:v.fee,fund:p.fund,net:v.net,reason,finalStop:p.stop,firstTrade:p.firstTrade,firstMark:p.firstMark,proxy:!q.trade});

 if(p.kind==='breakout'||p.kind==='fast')d.lastFlat[s+p.d]=t;
 delete d.positions[s];note(d,t,s+' · '+reason);
}
export function settle(d,{s,t,rate,price}){
 ok(pairs.includes(s)&&Number.isFinite(rate)&&price>0&&t<=Date.now()+1000);
 if(t<=d.start||t>d.end||t<=(d.fundLast[s]||0))return;
 d.fundLast[s]=t;
 const p=d.positions[s];
 let entry=p?.since<t?p:null,closed=null;
 if(!entry){
  closed=d.ledger.findLast(z=>z.s===s&&z.net!==null&&z.t>=t&&d.ledger.some(o=>o.n===z.n&&o.net===null&&o.t<t));
  if(!closed)return;
  entry=closed;
 }
 const delta=-Math.abs(entry.q*rate*price)*2;
 if(closed){
  d.wins+=+(closed.net+delta>0)-+(closed.net>0);closed.net+=delta;closed.fund+=delta;d.realized+=delta;
 }else p.fund+=delta;
 d.cash+=delta;d.eq+=delta;d.funding+=delta;d.settlements.push({s,t,rate,price,delta,n:entry.n});
}
const rounded=(v,tick,up)=>Number(((up?Math.ceil:Math.floor)(v/tick)*tick).toPrecision(13));
function enter(d,s,t,i,r){
 if(i.code.B!==d.oneSide)return '方向限制';
 const quote=d.quotes[s],px=quote.price,dir=i.code.B,kind=i.type.B,edge=i.edges.B;
 ok(pairs.includes(s)&&!d.positions[s]&&Math.abs(dir)===1&&i.bar>d.start&&i.start.B>d.start&&r.tick>0);
 if(Object.keys(d.positions).length>=2)return '已有两仓';
 if(['solo','shield'].includes(d.tag)&&Object.values(d.positions).some(p=>p.d===dir)){d.used[s]=i.bar;return '同向已有仓';}
 
 if(!quote.trade)return '等待成交行情';
 if(r.maxLever<LEVERAGE)return '合约杠杆不足';

 if((['breakout','fast','upturn','snap','holdhi','impulse','recross','restore','sync','touch','release','renew'].includes(kind))&&(dir*(px-edge)<=0||dir*(px-i.close)>.5*i.atr))return '复核未通过';
 if(Math.abs(px/i.close-1)>.005)return '价格偏离';
 if(kind==='retest'&&d.passive)return d.passive(d,s,t,i,r,mark(d,t).eq);
 const entry=i.passPrice??(quote.trade*(1+dir*SL));
 const {eq}=mark(d,t),budget=.05*eq*LEVERAGE;
 const q=dir*Math.floor(Math.floor(budget/(entry*r.step)+1e-10)*(i.portion??1))*r.step,N=Math.abs(q)*entry;
 const occupied=Object.entries(d.positions).reduce((n,[k,p])=>n+Math.abs(p.q)*d.quotes[k].price/leverageFor(d,p.n),0);
 if(!q||q*dir<=0||Math.abs(q)<r.minqty-1e-12||Math.abs(q)>r.maxqty||eq-occupied<N/LEVERAGE+N*F+Math.max(0,q*(entry-px)))return '可用余额或数量受限';
 const dist=Math.min(.02,Math.max(.008,2*i.atr/(i.reference||i.close)));
 let stop=rounded(entry*(1-dir*dist),r.tick,dir>0);let take=rounded(entry*(1+dir*dist*((['guard','lagbase'].includes(d.tag)?2:3))),r.tick,dir<0);
 if(kind==='tap'&&'SCKB'.includes(d.method)){
   const structural=Number(((Math.floor(d.floorPrice/r.tick+1e-7)-1)*r.tick).toFixed(8));
   const anchored=rounded(i.close*(1-dist),r.tick,true);
   stop=d.method==='K'?anchored:d.method==='C'?Math.max(stop,structural):structural;
   if(stop>=Math.min(px,entry))return 'invalid';
   if(stop<entry*.98-1e-7)return 'wide';
 }
 const margin=N/LEVERAGE,fee=N*F,goal=Math.max(4,.8*margin);
 // Budget uses the stated stop, estimated exit slippage and both commissions. No gap or funding known in advance.
 // Solve for the stop trigger whose estimated all-in loss, prior to funding or gaps, is 7.5% of pre-entry equity.
 const anchor=stop;
 if(['capstop','tail','mix'].includes(d.tag)){
  const target=(q*entry+fee-.075*eq)/(q-Math.abs(q)*F)/(1-dir*SL);
  stop=dir>0?Math.max(stop,rounded(target,r.tick,true)):Math.min(stop,rounded(target,r.tick,false));
  const out=stop*(1-dir*SL);
  ok(q*(out-entry)-fee-Math.abs(q)*out*F>=-.075*eq-1e-7);
 }
 const riskExit=stop*(1-dir*SL);
 if(d.tag==='cap'&&fee+Math.abs(q)*riskExit*F-q*(riskExit-entry)>.05*eq){d.used[s]=i.bar;return '计划风险超限';}
 
 ok(margin<=.05*eq+1e-7&&dir*(entry-stop)>0&&dir*(take-entry)>0&&q*dir>0&&(i.passPrice!=null||Math.abs(px/entry-1)<.01));
 if(kind==='range'){
  const b=i.box;
  if(dir*(px-edge)<=0||dir*(b.mid-px)<=0)return '离开半区';
  const far=dir>0?b.low-.25*i.atr:b.high+.25*i.atr;
  const structural=dir>0?Math.min(far,entry*.996):Math.max(far,entry*1.004);
  stop=rounded(structural,r.tick,dir>0);
  if(dir*(entry-stop)/entry>.012)return '止损太宽';
  const target=fillExit({d:dir,entry,q,fee,fund:0},b.mid).net;
  if(target<goal)return '中线空间不足';
  take=b.mid;
 }else if(dir===1&&!['impulse','recross','restore','sync','touch','release','renew'].includes(kind)){
  const status=d.filter(s,t,i,entry,q,goal,F,SL);
  if(status!=='pass')return status;
 }
 if(dir===-1&&s==='ETHUSDT'&&kind==='fast'&&!i.released&&'FGD'.includes(d.path)){
  const candidate={i,t,edge,quote:px};
  d.used[s]=i.bar;
  if(d.path==='D'){ok(!d.watch);d.watch=candidate;return '等待';}
  d.logWatch(candidate,t,'过滤');return '过滤';
 }
 if(dir===-1&&s==='ETHUSDT'&&kind==='fast'&&d.path==='S'){
  const scale=d.burst(s,i.bar);
  d.logVol(i,t,scale);
  if(!scale||scale[0]>scale[1]){d.used[s]=i.bar;return '波动过滤';}
 }
 if(!['range','impulse','recross','restore','sync','touch','release','renew'].includes(kind)&&!d.pass(s,i.bar,t,dir,kind)){d.used[s]=i.bar;return '环境过滤';}
 if(kind==='fast'&&s==='ETHUSDT'&&dir===-1&&d.mode2==='B'&&!i.released){
  ok(!d.watch);d.used[s]=i.bar;d.watch={i,t,edge,quote:px};return '观察五分钟'
 }
 if(kind==='impulse'&&dir<0&&s==='ETHUSDT'){
   if(['regime','doublegate'].includes(d.tag)&&!d.pass(s,i.bar,t,dir,'fast')){d.used[s]=i.bar;return '环境不匹配';}
   if(d.tag==='quiet'&&Object.keys(d.positions).length){d.used[s]=i.bar;return '已有仓';}
  }
  const n=++d.entries;
 d.positions[s]={n,s,q,d:dir,entry,stop,pre:eq,initialStop:stop,edge,take,dist,margin,notional:N,fee,fund:0,since:t,kind,goal,protected:false,tick:r.tick,signal:i.bar,setup:i.start.B};
 d.ledger.push({n,t,s,action:dir>0?'开多':'开空',q,fill:entry,net:null,fee,eqBefore:eq,anchor,margin,notional:N,reason:kind,signal:i.bar,setup:i.start.B,edge,ratio:i.v,er:i.er,goal,stop,take});
 d.used[s]=i.bar;d.cash-=fee;d.fees+=fee;mark(d,t);note(d,t,s+(dir>0?' 开多':' 开空'));
 return '管理持仓';
}

// Research only. No exchange methods. Build a frozen order from the known placement equity.
const pendingSet='PSBDTWH';
const snap=(x,tick,dir)=>Number(((dir>0?Math.floor(x/tick+1e-8):Math.ceil(x/tick-1e-8))*tick).toPrecision(13));
function submit(d,s,t,i,r,trigger){
 const v=d.variant,dir=i.code.B,market=d.quotes[s].trade;
 if('YKO'.includes(v))return enter(d,s,t,i,r);
 if(v==='Z')return enter(d,s,t,{...i,passPrice:market},r);
 ok(pendingSet.includes(v)&&!d.orders[s]&&!d.positions[s]&&i.origin==='fast');
 const tick=r.tick,limit=snap(v==='B'?(market+i.extreme)/2:v==='D'?trigger:i.extreme,tick,dir);
 const log={s,signal:i.bar,post:t,expiry:t+M*(v==='S'?5:15),dir,market,tick,limit,extreme:i.extreme,trigger,edge:i.edges.B,status:'pending',firstTouch:null};
 d.orderLog.push(log);
 if(dir*(market-limit)<=tick*1e-6){log.status='marketable';log.endAt=t;return 'cross'}
 // A synthetic ticket is priced now but cannot change the live paper state before a completed bar.
 const draft={...d,ledger:[],events:[],positions:{...d.positions},used:{...d.used}};
 const msg=enter(draft,s,t,{...i,passPrice:limit,portion:v==='H'?.5:1},r);
 if(msg!=='管理持仓'){log.status='reject';log.endAt=t;log.reject=msg;return 'reject'}
 const o=draft.ledger[0],p=draft.positions[s];
 Object.assign(log,{q:o.q,eqPost:o.eqBefore,stop:o.stop,take:o.take,margin:o.margin});
 d.orders[s]={log,o,p};
 return 'posted';
}
function endOrder(d,s,t,status){
 const a=d.orders[s];ok(a&&a.log.status==='pending');
 a.log.status=status;a.log.endAt=t;delete d.orders[s];
}
// Examine only the minute that has already closed. Recognize a fill before any cancel based on that close.
export function matchOrders(d,t,quotes,candles,inds,final=false){
 if(!Object.keys(d.orders).length)return 0;
 let extra=0;
 const equity=d.eq;
 for(const [s,{log,o,p}] of Object.entries(d.orders)){
  const u=t-M,dir=log.dir;
  ok(!d.positions[s]&&u>=log.post&&u<log.expiry&&d.last===u);
  const a=d.deals(s,u),mark=candles[s];
  ok(a[0]===u&&mark[0]===u&&a[5]>=0);
  const crossed=dir*(log.limit-a[dir>0?3:2])/log.tick,skip=d.variant==='W'&&u===log.post;
  if(!skip&&a[5]>0&&crossed>=-1e-6&&!log.firstTouch)log.firstTouch=u;
  if(!skip&&a[5]>0&&crossed>=(d.variant==='T'?0:1)-1e-6){
   // p.since is the minute label, not an assumed executable open price.
   const n=++d.entries;
   Object.assign(o,{t:u,n});Object.assign(p,{since:u,n});
   const overlap=dir*(mark[dir>0?3:2]-p.stop)<=0;
   Object.assign(log,{fillMinute:u,eqMinute:equity,extremePrint:a[dir>0?3:2],vol:a[5],overlap,
    entryGap:dir*(a[1]-log.limit)<=0,closeThrough:dir*(mark[4]-log.edge)<=0,
    ticks:crossed,qtyContracts:Math.abs(p.q)/d.unit(s)});
   ok(dir*(p.entry-log.limit)===0&&o.margin<=.05*log.eqPost+1e-7);
   d.positions[s]=p;d.ledger.push(o);d.used[s]=o.signal;
   d.cash-=o.fee;d.fees+=o.fee;extra++;
   endOrder(d,s,t,'fill');continue;
  }
  if(t>=log.expiry){endOrder(d,s,t,'expired');continue}
  if(final){endOrder(d,s,t,'end');continue}
  if(dir*(mark[4]-log.edge)<=0){endOrder(d,s,t,'invalid');continue}
  const i=inds[s];
  if(i.trend*dir<0){endOrder(d,s,t,'opposite');continue}
  if(i.bar>log.post&&i.code.B){endOrder(d,s,t,'new');continue}
  if(skip&&dir*(quotes[s].trade-log.limit)<=log.tick*1e-6){endOrder(d,s,t,'lateCross');continue}
 }
 return extra;
}

export function finish(d,t,why='15 天到期'){
 if(d.complete)return;
 const u=Math.min(t,d.end);
 for(const s of Object.keys(d.positions))exit(d,s,u,why);
 mark(d,u);d.queue={};d.waiting={};d.complete=true;d.finished=u;d.reason=why;
 d.curve.push([u,d.eq]);note(d,u,why);
}
export function tick(d,{t,quotes,inds,rules,candles={},rates=[],allow=true,warning=''}) {
 ok(!d.complete&&t>=d.last&&(t>d.last||!d.count)&&t<d.end);
 if(t-d.last>150000){d.gaps++;d.missed+=t-d.last-M;note(d,t,'采样中断，未回填交易')}
 d.last=t;d.count++;d.failures=0;d.message=warning;if(warning)d.issues++;
 for(const s of pairs)ok(quotes[s]?.price>0&&Math.abs(t-quotes[s].ts)<30000);
 d.quotes=quotes;
 for(const r of rates)if(r.t<=t)settle(d,r);
 const risk=mark(d,t);
 if(risk.eq<=risk.need){finish(d,t,'模拟维持保证金压力线');return}
 const minute=Math.floor(t/M)*M;
 const open=Object.values(d.positions),same=open.length===2&&open[0].d===open[1].d;
 if(same){
  const ref=open[1].pre;ok(open[1].since>=open[0].since);
  const levels=open.map(p=>fillExit(p,quotes[p.s].price).net);
  const combined=levels[0]+levels[1];
  const key=open.map(p=>p.n).join('-');
  const e=d.groups[key]??={key,first:open[1].since,last:t,ref,min:0,trigger:null,lowBound:0};
  e.last=t;e.min=Math.min(e.min,combined/ref);
  const adverse=open.reduce((sum,p)=>sum+fillExit(p,candles[p.s][p.d>0?3:2]).net,0);
  e.lowBound=Math.min(e.lowBound,adverse/ref);
  if(t>open[1].since&&['pair','tail','mix','weak'].includes(d.tag)&&combined<=-.10*ref){
    e.trigger=t;
    const affected=d.tag==='weak'?[open[levels[0]<=levels[1]?0:1]]:open;
    for(const a of affected)exit(d,a.s,t,'同向组合退出');
  }
 }
 
 for(const [s,p] of Object.entries(d.positions)){
  const i=inds?.[s],dir=p.d,px=quotes[s].price,last=candles[s];
  // A closed minute from before entry or from before the last stop update may not trigger a fill.
  const basis=d.tag==='last'?d.deals(s,t-M):last,proxy=d.tag==='last'?quotes[s].trade:px;
  const pierced=p.forced||basis&&basis[0]>=Math.max(p.since,p.changed||0)&&dir*(basis[dir>0?3:2]-p.stop)<=0;
  if(!p.protected&&['guard','last'].includes(d.tag)){
    const b=d.deals(s,t-M);
    if(!p.firstTrade&&(dir*(b[dir>0?3:2]-p.stop)<=0||dir*(quotes[s].trade-p.stop)<=0))p.firstTrade=dir*(b[dir>0?3:2]-p.stop)<=0?t-M:t;
    if(!p.firstMark&&(dir*(last[dir>0?3:2]-p.stop)<=0||dir*(px-p.stop)<=0))p.firstMark=dir*(last[dir>0?3:2]-p.stop)<=0?t-M:t;
  }
 
  if(p.kind==='range'){
   if(pierced||dir*(px-p.stop)<=0)exit(d,s,t,'止损');
   else if(dir*(px-p.take)>=0&&fillExit(p,quotes[s].trade).net>=p.goal)exit(d,s,t,'主动止盈');
   else if(t-p.since>=6*H)exit(d,s,t,'震荡超时');
   continue;
  }
  const trigger=(dir>0&&!(s==='BTCUSDT'&&d.arm==='L'))?px:i&&i.bar>p.since?i.close:null;
  if(!(d.noTrail&&p.kind==="fast")&&!pierced&&!p.protected&&trigger!=null&&dir*(trigger/p.entry-1)>=p.dist){
   p.stop=rounded(p.entry*(1+dir*.0025),p.tick,dir>0);p.protected=true;p.changed=t;
  }
  if(d.tag==='delay'&&!p.protected&&(pierced||dir*(proxy-p.stop)<=0||p.due)){
    if(!p.due){p.due=t+M;continue}
    ok(t===p.due);exit(d,s,t,'止损延后一分钟');continue;
  }
  const newbar=(t-M)%(5*M)===0&&t-M-10*M>=p.since;
  const lost=newbar&&[1,6].every(j=>dir*(d.closedPrice(s,t-j*M)-p.edge)<=0);
  const trendtrade=p.kind==='breakout'||p.kind==='fast'||p.kind==='retest';
  if(pierced||dir*(proxy-p.stop)<=0)exit(d,s,t,p.protected?'移动保护':'止损');
  else if(['fail','mix','snapback'].includes(d.tag)&&trendtrade&&!p.protected&&lost&&dir*(px-p.edge)<=0&&fillExit(p,px).net<0&&
   (d.tag!=='snapback'||dir*(px/p.entry-1)<=-.5*p.dist))exit(d,s,t,'两次五分钟失守');
  else if(d.tag==='flats'&&same&&!p.protected&&dir*(px/p.entry-1)<=-.5*p.dist)exit(d,s,t,'同向半程止损');
  else if((()=>{
    const val=fillExit(p,quotes[s].trade).net;
    if(['bank','breadth'].includes(d.tag)){
      const progress=dir*(px/p.entry-1)/p.dist;
      if(progress>=2&&val>=p.goal){
       p.paid=true;
       if(d.tag==='breadth'&&!d.sync(t,dir))return true;
      }
      if(d.tag==='bank'&&p.paid&&progress<=1.5&&val>=p.goal)return true;
    }
    if(d.tag!=='trail')return dir*(px-p.take)>=0&&val>=p.goal;
    if(p.trail==null&&dir*(px-p.take)>=0&&val>=p.goal)p.trail=val;
    if(p.trail==null)return false;
    p.trail=Math.max(p.trail,val);
    return val>=p.goal&&val<=p.trail*.75;
   })())exit(d,s,t,'主动止盈');
  else if(i&&i.bar>p.since&&dir*i.trend<0)exit(d,s,t,'小时区间反向');
  else if(s==='BTCUSDT'&&dir>0&&t-p.since>=H&&(d.arm==='X'||d.arm==='Y'&&p.kind==='breakout'))exit(d,s,t,'一小时退出');
  else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');
  else if(s==='ETHUSDT'&&dir===-1&&p.kind==='fast'&&'MU'.includes(d.path)&&
   (t===p.signal+6*M||d.path==='M'&&(t===p.signal+11*M||t===p.signal+16*M))){
   const lastClose=d.closedPrice(s,t-M);
   ok(p.edge>0&&p.since<=p.signal+4*M);
   if(lastClose>=p.edge&&px>=p.edge)exit(d,s,t,'收回前低');
   else {
    const net=fillExit(p,quotes[s].trade).net;
    const f=d.five(p.signal,p.edge,t,px,'持仓',net);
    if(f.alert&&net<=0){
     if(d.mode2==='D')p.dueExit=t+M;
     else if('APTV'.includes(d.mode2))exit(d,s,t,'半程失效');
    }
   }
  }
  else if(p.dueExit===t)exit(d,s,t,'延迟失效');
  else if(d.allGuard||p.kind==='tap'&&'PGB'.includes(d.method)){
   const net=fillExit(p,quotes[s].trade).net;
   p.best=Math.max(p.best??-Infinity,net);
   const qualify=net>=p.goal&&(d.method==='P'||p.best-net>=.25*p.goal);
   if(qualify&&p.ready===t-M)exit(d,s,t,'提前止盈');
   else p.ready=qualify?t:null;
  }


 }
 mark(d,t);
 const queue=new Map(Object.entries(d.queue)),held=new Map(Object.entries({...d.positions,...d.orders}));
 for(const [s,p] of queue)if(t-p.bar>=H)queue.delete(s);
 if(inds&&['back','twice','both','check'].includes(d.tag))for(const [s,p] of queue){
  const i=inds[s];ok(s==='BTCUSDT'&&p.code.B===-1);
  if(i.bar<=p.bar||i.bar===p.checked)continue;
  const fails=(i.close>=p.edges.B)?(p.fails||0)+1:0;
  if(fails>=(d.tag==='twice'?2:1)){
   queue.delete(s);d.cancelled.push({s,original:p.bar,edge:p.edges.B,close:i.close,time:t,fails});
  }else queue.set(s,{...p,checked:i.bar,fails});
 }
 
 const bar=Math.floor(t/SPAN)*SPAN;
 const ready=allow&&inds&&pairs.every(s=>inds[s]?.bar===bar);
 let list=ready&&bar>d.start&&t-bar>=M&&t-bar<5*M?pairs.filter(s=>inds[s].code.B===d.oneSide&&inds[s].start.B>d.start):[];
 if(d.rangeMode==='R')list=[];
 list=list.filter(s=>{
  const a=inds[s],v=d.arm; if(d.tag==='allow'&&a.code.B===1)return true;
  if(a.code.B===1&&['breakout','fast'].includes(a.type.B)){
    if(d.tag==='break'&&a.type.B==='breakout')return true;
    if(['drive','both'].includes(d.tag)&&a.type.B==='fast')return a.mom&&a.peer;
  }
 
  if(a.code.B===1&&d.skip!=null&&a.bar>=d.skip&&a.bar<d.skip+DAY)return false;
     if(s==='ETHUSDT'&&a.code.B===1){
    if(a.type.B==='fast'&&'FAT'.includes(d.method))return false;
    if(a.type.B==='breakout'&&'LAT'.includes(d.method))return false;
   }
   if(s!=='BTCUSDT'||a.code.B!==1)return true;
  if(v==='N')return false;
  if(!['breakout','fast'].includes(a.type.B))return true;
  return v==='H'&&(v!=='G'||a.v>=3);
 });
 let offers=new Map();
 if(ready&&(!queue.size||(candles.BTCUSDT&&candles.BTCUSDT[0]===minute-M))){
  const marks={BTCUSDT:{m:new Map([[minute-M,candles.BTCUSDT]])}};
  offers=offersAt({t:minute,queue,marks,indicators:inds,held,used:d.used,candidates:list,delay:['lagbase','lagwide'].includes(d.tag)?2:1,mode:'B'});
 }
 d.queue=Object.fromEntries(queue);
 for(const s of pairs){
  const i=inds?.[s];
  d.status[s]=d.positions[s]?'管理持仓':d.queue[s]?'等待 BTC 反弹':!ready?'等待完整行情':bar<=d.start?'等待新收盘':d.waiting[s]?'等待回踩':i.code.B?(d.used[s]===bar?'信号已用':t-bar<M?'等待确认时间':t-bar>=5*M?'信号已过期':'等待执行'):i.reason||'等待信号';

  if(s==='ETHUSDT'&&d.watch&&t===d.watch.i.bar+6*M){
   const p=d.watch,last=d.closedPrice(s,t-M),now=quotes[s].price;
   const f=d.five(p.i.bar,p.edge,t,now,'待开',null);
   const why=d.positions[s]||offers.has(s)?'冲突':!f.follow?'未守住':enter(d,s,t,{...p.i,released:true},rules[s]);
   f.result=why;
   d.logWatch(p,t,why);delete d.watch;
  }
  if(s==='BTCUSDT'&&d.probe){
   const p=d.probe;delete d.probe;
   const px=quotes[s].price,dir=p.tap?'tap':'pre';
   ok(t===p.time+M&&p.time>d.start);
   const deep=p.edge-.25*p.atr,wide=p.edge-p.atr;
   const priceOK=p.wave?px>=deep&&px<=p.edge+.25*p.atr:!p.tap?px<=p.edge&&px>=deep:p.late?
     (px>p.initial&&px<=p.edge+.5*p.atr&&(d.arm!=='C'||px>p.edge)):
     px<=p.edge&&px>=wide&&(p.shallow?px>=deep:px<deep);
   const busy=!!(d.positions[s]||offers.has(s)||queue.has(s)||d.deferred[s]);
   const log={at:p.at,t,px,priceOK,busy,outcome:busy?'busy':'price'};
   if(p.tap)d.attempts.push(log);
   if(!busy&&priceOK&&px-p.close<=.5*p.atr){
    const obj={bar:p.time,close:p.close,reference:p.close,atr:p.atr,er:null,v:p.ratio,code:{B:1},edges:{B:p.edge},type:{B:dir},start:{B:p.at}};
    d.status[s]=log.outcome=enter(d,s,t,obj,rules[s]);
   }
  }
  const test=d.test[s];
  if(test&&test.bar+6*M===t){
   delete d.test[s];
   const dir=test.code.B,level=dir>0?test.high:test.low,cl=d.closedPrice(s,t-M),px=quotes[s].price;
   const log=d.diag.find(x=>x.s===s&&x.signal===test.bar);
   ok(log&&test.bar===i.bar&&!d.positions[s]&&!offers.has(s)&&!d.queue[s]);
   log.cl5=cl;log.px6=px;
   log.result=dir*(cl-level)<=0?'noBreak':dir*(px-level)<=0?'lost':
     dir*(px-cl)>.5*test.atr?'drift':enter(d,s,t,{...test,close:cl,reference:cl},rules[s]);
   log.blocked=log.result!=='管理持仓';
  }
  const w=d.deferred[s];
  if(w&&t===w.due){
   const a=w.i,dir=a.code.B,edge=a.edges.B;
   const last=d.closedPrice(s,t-M),px=quotes[s].price;
   const floor=d.variant==='N'?(edge+a.extreme)/2:a.extreme;
   const held=dir*(last-edge)>0&&(!true||[1,2,3,4,5].every(j=>dir*(d.closedPrice(s,t-j*M)-edge)>0));
   const event={s,signal:a.bar,at:t,level:floor,dir,edge,close:last,px};
   delete d.deferred[s];
   if((i.bar>a.bar&&i.code.B)||d.positions[s]||offers.has(s)||queue.has(s))event.reason='conflict';
   else if(!held)event.reason='lost';
   else if(dir*(last-floor)<=0){
    if(d.tag!=='first'&&t<a.bar+SPAN+M){
     d.deferred[s]={i:a,due:t+5*M};event.reason='watch';
    }else event.reason='expired';
   }
   else if(dir*(px-floor)<=0||dir*(px-last)>.5*a.atr)event.reason='drift';
   else{
    event.reason=d.variant==='L'?enter(d,s,t,{...a,close:last,reference:last},rules[s]):submit(d,s,t,{...a,close:last,reference:last},rules[s],a.close);
    if(event.reason==='管理持仓')event.reason='fill';
   }
   d.delayLog.push(event);
  }
  const box=d.box?.[s];
  if(box&&t===box.t+(d.rangeMode==='D'?2:1)*M){
   const use=box.range?['M','D','B','R'].includes(d.rangeMode):['N','B'].includes(d.rangeMode);
   if(use){
    const i={bar:box.t,close:box.close,box,atr:box.atr,code:{B:box.dir},type:{B:'range'},edges:{B:box.edge},start:{B:box.t}};
    const why=d.positions[s]?'持仓':offers.has(s)||d.queue[s]||d.deferred[s]?'趋势优先':enter(d,s,t,i,rules[s]);
    d.recordRange(box,t,why);
   }
  }
  if(s==='ETHUSDT'&&d.chk?.due===t){
    const a=d.chk.a;delete d.chk;ok(a.bar+6*M===t&&!offers.has(s));
    if(!d.positions[s]&&d.closedPrice(s,t-M)<a.floor&&quotes[s].price<a.floor)
      d.status[s]=enter(d,s,t,a,rules[s]);
   }
   if(offers.has(s)&&!d.positions[s]){
   const a=offers.get(s);
   const bypass=d.variant==='C'?a.power&&a.dry:d.variant==='V'?a.dry:d.variant==='X'?a.power:false;
   if(!bypass&&'YKO'.includes(d.variant)&&a.type.B==='retest'&&(a.origin==='fast'||d.variant==='O')){
    if(!d.deferred[s]){
     ok(t<=a.bar+4*M&&a.extreme>0);
     d.deferred[s]={i:a,due:a.bar+6*M};
    }
   }else{
    if(a.type.B==='breakout'||a.type.B==='fast'){
     const direction=a.code.B,stamp=d.lastFlat[s+direction],v=d.arm;
     const repeat=stamp!=null&&stamp>=a.bar-H&&stamp<=a.bar;
     const defer=false;
     const blocked=a.crowded;
     if(!d.diag.some(x=>x.signal===a.bar&&x.s===s))d.diag.push({signal:a.bar,s,at:t,d:direction,kind:a.type.B,repeat,blocked,stamp,high:a.high,low:a.low,close:a.close,risk:a.risk,crowded:a.crowded,mom:a.mom,peer:a.peer,atr:a.atr,defer});
     if(defer){d.test[s]=a;d.used[s]=a.bar;continue}
     if(blocked){d.used[s]=a.bar;continue}
    }
    if(d.tag==='confirm'&&a.type.B==='impulse'&&a.code.B===-1){
     ok(!d.chk&&s==='ETHUSDT');d.used[s]=a.bar;d.chk={due:a.bar+6*M,a};
    }else d.status[s]=enter(d,s,t,a,rules[s]);
   }
  }

 }
 mark(d,t);
 if(!d.curve.length||Math.floor(d.curve.at(-1)[0]/SPAN)!==bar)d.curve.push([t,+d.eq.toFixed(8)]);
}
export function check(d){
 ok(d.mode==='paper'&&d.venue==='OKX'&&d.version===RUN&&d.end-d.start===d.span&&(Number.isInteger(d.span/DAY)&&d.span>=DAY&&d.span<=699*DAY||d.span===22*H)&&d.last>=d.start&&d.last<=d.end);
 if(d.leverageChange){
  const a=d.leverageChange;
  ok(a.from===30&&a.to===LEVERAGE&&Number.isSafeInteger(a.through)&&a.through>=0&&a.through<=d.entries&&a.at>=d.start);
 }
 ok(Object.entries(policy).every(([k,v])=>d.policy[k]===v));
 let net=0,fees=0,win=0,closed=0,n=0,last=d.start;
 const pending={};
 for(const r of d.ledger){
  ok(pairs.includes(r.s)&&r.t>=last&&r.t<=d.end&&r.fee>0&&r.fill>0&&r.q*(r.action.endsWith('多')?1:-1)>0);
  last=r.t;fees+=r.fee;
  if(r.net===null){
   ok(!pending[r.s]&&r.n===++n&&r.signal>d.start&&r.setup>d.start&&r.signal<=r.t);
   ok(r.margin<=.05*r.eqBefore+1e-7&&closeTo(r.notional,r.margin*leverageFor(d,r.n))&&closeTo(r.notional,Math.abs(r.q)*r.fill)&&r.goal>=4);
   pending[r.s]=r;
  }else{
   const o=pending[r.s];ok(o&&o.n===r.n&&r.q===o.q&&closeTo(r.net,r.q*(r.fill-o.fill)-r.fee-o.fee+r.fund));
   delete pending[r.s];closed++;win+=+(r.net>0);net+=r.net;
  }
 }
 let cash=50+net,float=0;
 for(const [s,p] of Object.entries(d.positions)){
  const o=pending[s];ok(o&&o.n===p.n&&o.q===p.q&&o.fill===p.entry&&p.d*(p.take-p.stop)>0);
  cash+=p.fund-p.fee;float+=p.q*(d.quotes[s].price-p.entry);delete pending[s];
 }
 ok(!Object.keys(pending).length&&Object.keys(d.positions).length<=2&&(!d.complete||!Object.keys(d.positions).length));
 ok(n===d.entries&&win===d.wins&&closed===d.closed&&closeTo(d.realized,net)&&closeTo(fees,d.fees)&&closeTo(d.cash,cash)&&closeTo(d.eq,cash+float)&&closeTo(d.funding,d.settlements.reduce((v,q)=>v+q.delta,0)));
}
