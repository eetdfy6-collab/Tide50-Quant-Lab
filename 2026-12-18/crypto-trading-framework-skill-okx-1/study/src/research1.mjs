// Tide50 · paper simulation only. All timestamps are integer UTC milliseconds.
export const H=3600000,DAY=24*H,SL=.0006,F=.0005,W=100;
export const pairs=['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT'];
export const names={breakout:'5分钟顺势突破',base:'15分钟确认突破'};
import {RUN,FROM,UNTIL} from './rules.mjs';
export function ok(value,message='invalid data'){if(!value)throw Error(message)}
export function check(d,now){
 ok(d.mode==='paper' && d.venue==='OKX' && !d.complete && d.version===RUN && d.start>=FROM && d.start<UNTIL && d.end===d.start+15*DAY,'仅接受本次未结束的 15 天模拟盘');
 ok(d.start<=d.last && d.last<=now+10000 && now<d.end,'账本时钟或期限异常');
 ok(Object.keys(d.accounts).length===2 && d.count>0);
 for(const k of Object.keys(names)){
  const a=d.accounts[k];ok(a.kind===k && Number.isFinite(a.eq) && Number.isFinite(a.cash));
  ok(Object.keys(a.positions).every(s=>pairs.includes(s)));
  if(d.signalPolicy){
   ok(!a.brake&&!a.locked&&!a.rest&&Object.keys(a.positions).length<=MAX_POSITIONS,'连续模拟状态异常');
   for(const p of Object.values(a.positions))ok(p.stop>0&&p.take>0&&(p.take-p.stop)*p.qty>0,'止盈止损异常');
  }
  ok(a.closed===a.realized.length && a.ledger.length===2*a.closed+Object.keys(a.positions).length);
  if(d.positionPolicy){
   const policy=d.positionPolicy;
   ok(policy.initialMargin===MARGIN&&policy.leverage===LEVERAGE&&policy.notional===NOTIONAL&&d.margin==='cross'&&d.leverage===LEVERAGE);
   for(const row of a.ledger.slice(policy.before[k].rows)){
    if(row[7]==null)ok(verifiesSize(row[3],row[4])&&row[9]===NOTIONAL&&row[10]===MARGIN&&row[11]===LEVERAGE,'开仓核对失败');
   }
  }
  const v=50+a.ledger.reduce((p,row)=>p+(row[7]??0),0)+Object.values(a.positions).reduce((p,x)=>p+x.fund-x.fee,0);
  ok(Math.abs(v-a.cash)<1e-6,'模拟账本未通过资金核对');
 }
}
function step(x,z,up=false){
 // Decimal-string rounding matching Python Decimal for exchange tick and step sizes.
 const parts=n=>{const [p,e]=String(n).toLowerCase().split('e');const [l,r='']=p.split('.');return [BigInt(l+r),r.length-Number(e||0)]};
 const [a,b]=parts(x),[c,d]=parts(z);const h=Math.max(b,d,0);
 const y=a*10n**BigInt(h-b),u=c*10n**BigInt(h-d);
 const m=up?(y+u-1n)/u:y/u;
 return Number(String(m*c)+'e'+(-d));
}
export const MAX_POSITIONS=5;
export const MARGIN=5,LEVERAGE=30,NOTIONAL=MARGIN*LEVERAGE;
const fillAt=(px,side)=>px*(1+side*SL);
const verifiesSize=(qty,entry)=>Math.abs(Math.abs(qty)*entry-NOTIONAL)<1e-8;
export const M=60000,FIVE=5*M;
export {derive as signals} from "./rules.mjs";
export function sizing(kind,eq,px,i,r){
 const base=kind==='base',dist=base?Math.max(.008,Math.min(.02,2*i.atr/i.close)):Math.max(.006,Math.min(.012,1.8*i.atr/i.close));
 // The simulator supports fractional contracts to keep entry notional exact.
 const fill=fillAt(px,i.side||0);
 const q=NOTIONAL/fill;
 if(!(fill>0&&Number.isFinite(fill))||eq<MARGIN+NOTIONAL*(F+SL/(1-SL))||
    q<r.minqty||q>r.maxqty||NOTIONAL<r.minimum)return [0,dist];
 return [q,dist];
}
function mark(a,t,px,record=false){
 const v=a.eq=a.cash+Object.entries(a.positions).reduce((sum,[s,p])=>sum+p.qty*(px[s]-p.entry),0);
 ok(Number.isFinite(v));const day=Math.floor((t+8*H)/DAY);
 if(day!==a.day)Object.assign(a,{day,opening:v,brake:false,entries:0});
 // Losses stay in the ledger. Only per-position exits apply.
 a.high=Math.max(a.high,v);a.dd=Math.max(a.dd,1-v/a.high);
 if(record){
  if(a.curve.length&&Math.floor(a.curve.at(-1)[0]/900000)===Math.floor(t/900000))a.curve.pop();
  a.curve.push([t,Number(v.toFixed(8))]);
 }
}
function open(a,t,s,price,i,r,q,dist){
 const d=q>0?1:-1,entry=fillAt(price,d),fee=NOTIONAL*F;
 ok(verifiesSize(q,entry),'模拟开仓金额异常');
 const stop=step(entry*(1-d*dist*(a.variant==='wide'?1.25:1)),r.tick,d>0),take=step(entry*(1+d*dist*(a.variant==='target'?2.5:2)),r.tick,d<0);
 ok(stop>0&&(entry-stop)*d>0&&(take-entry)*d>0);
 a.entries=(a.entries||0)+1;a.cash-=fee;a.fees+=fee;a.taken[s]=i.bar;
 a.positions[s]={level:i.level,...(a.kind==='breakout'?{model:i.model}:{}),qty:q,entry,notional:NOTIONAL,initialMargin:MARGIN,leverage:LEVERAGE,since:t,fee,fund:0,stop,take,dist,protected:false};
 a.ledger.push([t,s,d>0?'开多':'开空',q,entry,fee,0,null,names[a.kind]+' · '+i.setup,NOTIONAL,MARGIN,LEVERAGE,i.features]);
}
function close(a,t,s,px,why){
 const p=a.positions[s],q=p.qty,fill=px*(1-Math.sign(q)*SL),fee=Math.abs(q)*fill*F;
 delete a.positions[s];
 const pnl=q*(fill-p.entry)-fee,net=pnl-p.fee+p.fund;
 a.fees+=fee;a.cash+=pnl;a.closed++;a.wins+=Number(net>0);a.losses=net<0?a.losses+1:0;
 a.realized.push([p.since,t,s,q]);
 a.ledger.push([t,s,q>0?'平多':'平空',q,fill,fee,p.fund,net,why,p.notional??null,p.initialMargin??null,p.leverage??null]);
}
function exit(a,p,i,px,r,t){
 const d=Math.sign(p.qty);
 if(i&&!p.protected&&i.bar>p.since&&(i.close/p.entry-1)*d>=p.dist){
  const stop=step(p.entry*(1+d*.0025),r.tick,d>0);
  if((stop-p.stop)*d>0)Object.assign(p,{stop,protected:true});
 }
 if((px-p.stop)*d<=0)return p.protected?'移动止损':'止损';
 if((px-p.take)*d>=0)return '止盈';
 if(i&&i.bar>p.since&&(p.model??i.model)!=='reclaim'&&i.trend*d<0)return '小时区间反向';
 if(a.variant==='invalid'&&i&&i.bar>p.since&&d*(i.close-p.level)<=0)return '结构失效';
 if(t-p.since>=(a.kind==='base'?12*H:120*M))return '持仓超时';
 return '';
}
export function cycle(a,t,inds,prices,rules,switchAt=0){
 mark(a,t,prices);
 for(const [s,p] of Object.entries(a.positions)){
  const why=exit(a,p,inds?.[s]?.[a.kind],prices[s],rules[s],t);if(why)close(a,t,s,prices[s],why);
 }
 mark(a,t,prices);
 for(const s of pairs){
  const k=a.kind,i=inds?.[s]?.[k],p=prices[s],r=rules[s];
  if(!i){a.status[s]=a.positions[s]?'持仓保护中':'等待完整行情';continue}
  const held=Object.values(a.positions);
  const free=a.eq-held.reduce((n,v)=>n+(v.initialMargin??Math.abs(v.qty*v.entry)/LEVERAGE),0);
  const [q,dist]=sizing(k,free,p,i,r);
  const block=a.positions[s]?'管理持仓':!q?'保证金或数量不符':!i.side?i.reason:held.length>=MAX_POSITIONS?'仓位已满':
   i.bar<=switchAt?'等待新收盘':i.bar<=(a.taken[s]||0)?'信号已用':t<i.bar||t-i.bar>=(k==='base'?5:3)*M?'信号已过期':Math.abs(p/i.close-1)>(k==='base'?.005:.003)?'价格偏离':'';
  if(!block&&a.variant==='cap'&&held.filter(v=>Math.sign(v.qty)===i.side).length>=2){a.status[s]='同向已满';continue}
  if(!block){open(a,t,s,p,i,r,q*i.side,dist);mark(a,t,prices)}
  a.status[s]=block||'管理持仓';
 }
 mark(a,t,prices,true);
}
export function settle(d,s,t,rate,price){
 if(t<d.start||t>=d.end||t<=(d.rates[s]||0))return;
 for(const a of Object.values(d.accounts)){
  const p=a.positions[s];let delta;
  if(p&&p.since<t){
   if(t<=(p.fund_t||0))continue;
   delta=-p.qty*rate*price;p.fund_t=t;p.fund+=delta;
  }else{
   const j=a.realized.findIndex(([b,e,sym])=>sym===s&&b<t&&t<=e);if(j<0)continue;
   delta=-a.realized[j][3]*rate*price;
   const row=a.ledger.filter(r=>r[7]!=null)[j];
   a.wins+=Number(row[7]+delta>0)-Number(row[7]>0);row[6]+=delta;row[7]+=delta;
  }
  a.cash+=delta;a.funding+=delta;
 }
 d.rates[s]=t;
}
export function event(d,t,msg){d.events.unshift([t,msg]);d.events.length=Math.min(50,d.events.length)}
function gap(d,t){
 const diff=t-d.last;d.largest=Math.max(diff,d.largest);
 if(diff>150000){d.missed+=diff-60000;d.gaps.push([d.last,t]);event(d,t,'观测间隔 '+(diff/60000).toFixed(1)+' 分钟，未补造期间交易')}
}
export function advance(d,t,inds,marks,rules){
 ok(!d.complete&&t<d.end&&t>d.last);
 const px={};
 for(const s of pairs){
  const m=marks[s];ok(Math.abs(t-m.ts)<=30000,'标记价格过期');
  if(inds?.[s])for(const i of Object.values(inds[s]))ok(m.ts>=i.bar&&t>=i.bar&&t<i.bar+i.span,'信号时间错位');
  px[s]=m.price;
 }
 if(inds&&!d.switchAt){
  ok(Object.values(d.accounts).every(a=>!Object.keys(a.positions).length&&!a.ledger.length),'切换前需复核已有成交');
  d.switchAt=t;d.version=RUN;
  d.baseline=Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,closed:a.closed}]));
  event(d,t,'新实验首次有效行情，两组各 50 U，等待本轮新收盘');
 }
 if(!d.positionPolicy){
  ok(d.mode==='paper'&&d.margin==='cross'&&d.leverage===LEVERAGE,'模拟配置异常');
  d.positionPolicy={since:t,initialMargin:MARGIN,leverage:LEVERAGE,notional:NOTIONAL,fractional:true,
    before:Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,closed:a.closed,rows:a.ledger.length}]))};
  event(d,t,'新开仓固定 5 U 初始保证金 × 30 倍，按 150 U 模拟成交，允许小数数量');
 }
 if(!d.signalPolicy){
  ok(d.mode==='paper'&&d.venue==='OKX'&&d.version===RUN,'非本轮模拟账本');
  d.signalPolicy={since:t,perTrade:true,dailyCap:null,lossPause:false,cooldown:0,maxPositions:MAX_POSITIONS,
   before:Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,closed:a.closed,rows:a.ledger.length}]))};
  for(const a of Object.values(d.accounts))Object.assign(a,{brake:false,locked:false,rest:0,cool:{}});
  event(d,t,'启用逐笔止盈止损，每组最多同时持有 5 个不同币种，取消亏损停单、每日次数上限和冷却');
 }
 if(!d.fastPolicy){
  const a=d.accounts.breakout;
  for(const p of Object.values(a.positions))p.model??='reclaim';
  d.fastPolicy={since:t,model:'edge-drive',eq:a.eq,closed:a.closed,rows:a.ledger.length};
  event(d,t,'短线改为 5 分钟顺势突破，原账本保留，波段组不变');
 }
 gap(d,t);
 for(const a of Object.values(d.accounts)){
  const n=a.ledger.length;
  cycle(a,t,inds,px,rules,Math.max(d.switchAt||0,d.signalPolicy.since,a.kind==='breakout'?d.fastPolicy.since:0));
  for(const row of a.ledger.slice(n))event(d,t,names[a.kind]+' '+row[1]+' '+row[2]+' · '+row[8]);
 }
 for(const s of pairs){
  const i=inds?.[s]?.breakout,p=px[s];
  d.quotes[s]={price:p,rate:marks[s].rate,min:rules[s].minimum,trend:i?.trend||0,atr:i?.atr||0,
   size:i?sizing('breakout',d.accounts.breakout.eq,p,i,rules[s])[0]:0};
 }
 d.last=t;d.count++;d.message='';d.pid=0;
}
export function finish(d,t,reason){
 if(d.complete)return;
 t=Math.min(t,d.end);gap(d,t);
 const prices=Object.fromEntries(pairs.map(s=>[s,d.quotes[s].price]));
 for(const a of Object.values(d.accounts)){
  for(const s of Object.keys(a.positions))close(a,t,s,prices[s],'期末模拟结算');
  mark(a,t,prices,true);
  for(const s of pairs)a.status[s]='已结束';
 }
 Object.assign(d,{complete:true,reason,finished:t,message:'',pid:0});
 event(d,t,reason+'，按最后有效标记价及滑点结算');
}
