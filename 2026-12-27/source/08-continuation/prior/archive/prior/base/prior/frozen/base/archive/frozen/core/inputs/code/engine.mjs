// Tide50 · paper simulation only. All timestamps are integer UTC milliseconds.
export const H=3600000,DAY=24*H,SL=.0006,F=.0005,W=100;
export const pairs=Object.freeze(['BTCUSDT','ETHUSDT']);
const historyPairs=[...pairs,'BNBUSDT','SOLUSDT','XRPUSDT'];
export function tracked(d){
 return historyPairs.filter(s=>pairs.includes(s)||Object.values(d.accounts).some(a=>Object.hasOwn(a.positions,s)));
}
export const names={long:'只做多',short:'只做空'};
export const direction={long:1,short:-1};
import {RUN,FROM,UNTIL,SHORT_VOLUME} from './rules.mjs';
export function ok(value,message='invalid data'){if(!value)throw Error(message)}
export function check(d,now){
 ok(d.mode==='paper' && d.venue==='OKX' && !d.complete && d.version===RUN && d.start>=FROM && d.start<UNTIL && d.end===UNTIL,'仅接受本次未结束的多空模拟盘');
 ok(d.start<=d.last && d.last<=now+10000 && now<d.end,'账本时钟或期限异常');
 ok(Object.keys(d.accounts).length===2 && d.count>0);
 for(const k of Object.keys(names)){
  const a=d.accounts[k];ok(a.kind===k && Number.isFinite(a.eq) && Number.isFinite(a.cash));
  ok(Object.keys(a.positions).every(s=>historyPairs.includes(s)));
  const policy=d.positionPolicy;
  ok(d.margin==='cross'&&d.leverage===LEVERAGE&&policy.leverage===LEVERAGE&&policy.notional===NOTIONAL&&policy.initialMargin===MARGIN);
  ok(policy.symbols?.join()===pairs.join()&&policy.since>=d.start&&policy.since<=d.last);
  ok(d.signalPolicy.maxPositions===MAX_POSITIONS);
  ok(!a.brake&&!a.locked&&!a.rest&&Object.keys(a.positions).length<=(Object.keys(a.positions).some(s=>!pairs.includes(s))?5:MAX_POSITIONS));
  ok(a.closed===a.realized.length && a.ledger.length===2*a.closed+Object.keys(a.positions).length);
  const pending=new Map();
  for(const row of a.ledger){
   const [time,s,act,q,fill,fee,fund,net]=row;
   const source=net==null?row:pending.get(s);
   ok(source,'缺少对应开仓');
   const legacy=source[0]<policy.since;
   const leverage=legacy?30:LEVERAGE;
   ok((legacy?historyPairs:pairs).includes(s)&&Math.sign(q)===direction[k]&&row[9]===MARGIN*leverage&&row[10]===MARGIN&&row[11]===leverage,'成交方向或金额不符');
   if(net==null){
    ok(!pending.has(s)&&verifiesSize(q,fill,row[9])&&act===(q>0?'开多':'开空'),'重复或无效开仓');
    pending.set(s,row);
   }else{
    const r=pending.get(s);
    ok(r&&r[0]<=time&&r[3]===q&&act===(q>0?'平多':'平空')&&Math.abs(net-(q*(fill-r[4])-r[5]-fee+fund))<1e-7,'平仓账本异常');
    pending.delete(s);
   }
  }
  ok(pending.size===Object.keys(a.positions).length);
  for(const [s,p] of Object.entries(a.positions)){
   ok(pending.get(s)?.[0]===p.since&&p.notional===pending.get(s)[9]&&p.initialMargin===pending.get(s)[10]&&p.leverage===pending.get(s)[11]&&pending.get(s)[3]===p.qty&&pending.get(s)[4]===p.entry&&p.stop>0&&p.take>0&&(p.take-p.stop)*p.qty>0);
   ok(!(d.accounts.long.positions[s]&&d.accounts.short.positions[s]),'同币仓位冲突');
  }
  ok(Math.abs(a.eq-a.cash-Object.entries(a.positions).reduce((n,[s,p])=>n+p.qty*(d.quotes[s].price-p.entry),0))<1e-6,'权益异常');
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
export const MAX_POSITIONS=pairs.length;
export const MARGIN=5,LEVERAGE=100,NOTIONAL=MARGIN*LEVERAGE;
const fillAt=(px,side)=>px*(1+side*SL);
const verifiesSize=(qty,entry,amount=NOTIONAL)=>Math.abs(Math.abs(qty)*entry-amount)<1e-8;
export const M=60000,FIVE=5*M;
export {derive as signals} from "./rules.mjs";
export function sizing(kind,eq,px,i,r){
 const dist=Math.max(.008,Math.min(.02,2*i.atr/i.close));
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
 ok(d===direction[a.kind]&&i.side===d&&verifiesSize(q,entry),'模拟开仓金额异常');
 const stop=step(entry*(1-d*dist),r.tick,d>0),take=step(entry*(1+d*dist*2),r.tick,d<0);
 ok(stop>0&&(entry-stop)*d>0&&(take-entry)*d>0);
 a.entries=(a.entries||0)+1;a.cash-=fee;a.fees+=fee;a.taken[s]=i.bar;
 a.positions[s]={minuteProtect:d>0,entryType:i.entryType,volumeRatio:i.volumeRatio,edge:i.edge,signalBar:i.bar,rateRef:i.rateRef,rateTime:i.rateTime,qty:q,entry,notional:NOTIONAL,initialMargin:MARGIN,leverage:LEVERAGE,since:t,fee,fund:0,stop,take,dist,protected:false};
 a.ledger.push([t,s,d>0?'开多':'开空',q,entry,fee,0,null,names[a.kind]+' · '+i.setup,NOTIONAL,MARGIN,LEVERAGE,i.bar,i.edge,i.volumeRatio,i.rateRef,i.rateTime]);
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
 const trigger=p.minuteProtect&&d>0&&t>p.since?px:(i&&i.bar>p.since?i.close:null);
 if(!p.protected&&trigger!=null&&(trigger/p.entry-1)*d>=p.dist){
  const stop=step(p.entry*(1+d*.0025),r.tick,d>0);
  if((stop-p.stop)*d>0)Object.assign(p,{stop,protected:true});
 }
 if((px-p.stop)*d<=0)return p.protected?'移动止损':'止损';
 if((px-p.take)*d>=0)return '止盈';
 if(i&&i.bar>p.since&&i.trend*d<0)return '小时区间反向';
 if(t-p.since>=12*H)return '持仓超时';
 return '';
}
export function cycle(d,t,inds,prices,rules,canEnter=true){
 // Both books exit first. A reversal can never hedge or depend on account iteration order.
 const accounts=Object.values(d.accounts);
 for(const a of accounts){
  mark(a,t,prices);
  for(const [s,p] of Object.entries(a.positions)){
   const why=exit(a,p,inds?.[s],prices[s],rules[s],t);
   if(why)close(a,t,s,prices[s],why);
  }
  mark(a,t,prices);
 }
 for(const a of accounts){
  const k=a.kind,side=direction[k];
  for(const s of pairs){
   const i=inds?.[s],price=prices[s],r=rules[s];
   if(a.positions[s]){a.status[s]='管理持仓';continue}
   if(!i||!canEnter){a.status[s]='等待完整行情';continue}
   if(i.side!==side){a.status[s]=i.side===-side?'方向不符':i.reason||'等待信号';continue}
   const held=Object.values(a.positions);
   const free=a.eq-held.reduce((n,v)=>n+v.initialMargin,0);
   const [q,dist]=sizing(k,free,price,i,r);
   const block=!(r.maxLever>=LEVERAGE)?'合约杠杆上限不足或未知':accounts.some(x=>x.positions[s])?'已有同币仓位':!q?'保证金或数量不符':held.length>=MAX_POSITIONS?'仓位已满':
    i.bar<=Math.max(d.switchAt,d.swing?.since||0,d.update23?.since||0,d.positionPolicy?.since||0)?'等待新收盘':i.bar<=(a.taken[s]||0)?'信号已用':t<i.bar||t-i.bar>=5*M?'信号已过期':
    Math.abs(price/i.close-1)>.005?'价格偏离':'';
   if(!block){
    const rate=d.latest[s];
    open(a,t,s,price,{...i,rateRef:rate.rate,rateTime:rate.t},r,q*side,dist);
    mark(a,t,prices);
   }
   a.status[s]=block||'管理持仓';
  }
  mark(a,t,prices,true);
 }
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
function policy100(t){
 return {since:t,initialMargin:MARGIN,leverage:LEVERAGE,notional:NOTIONAL,fractional:true,symbols:[...pairs]};
}
export function updateWave(d,t){
 const prev=d.positionPolicy;
 if(prev?.leverage===LEVERAGE&&prev.symbols?.join()===pairs.join())return;
 ok(d.mode==='paper'&&d.venue==='OKX'&&d.version===RUN&&!d.complete&&t>d.last&&t<d.end,'模拟升级时点无效');
 ok(d.leverage===30&&prev.leverage===30&&prev.initialMargin===MARGIN&&prev.notional===150,'原波段参数异常');
 d.wave100={since:t,previous:{...prev},before:Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,rows:a.ledger.length,closed:a.closed}]))};
 d.positionPolicy=policy100(t);d.leverage=LEVERAGE;
 d.signalPolicy.maxPositions=MAX_POSITIONS;
 event(d,t,'波段新仓仅 BTC、ETH · 5 U × 100 倍全仓 · 每笔 500 U，历史仓位按原参数结算');
}
export function advance(d,t,inds,marks,rules,canEnter=true){
 ok(!d.complete&&t<d.end&&t>d.last&&d.mode==='paper'&&d.venue==='OKX');
 const px={};
 for(const s of tracked(d)){
  const m=marks[s],i=inds?.[s];
  ok(m.price>0&&Math.abs(t-m.ts)<=30000,'标记价格过期');
  if(i)ok(m.ts>=i.bar&&t>=i.bar&&t<i.bar+i.span,'信号时间错位');
  px[s]=m.price;
 }
 if(!d.switchAt){
  ok(inds&&Object.values(d.accounts).every(a=>!Object.keys(a.positions).length&&!a.ledger.length),'启动状态异常');
  d.switchAt=t;d.version=RUN;
  d.leverage=LEVERAGE;d.positionPolicy=policy100(t);
  d.signalPolicy={since:t,model:'confirm-volume',minVolume:1.5,period:15,dailyCap:null,lossPause:false,cooldown:0,maxPositions:MAX_POSITIONS};
 }
 updateWave(d,t);
 if(!d.swing){
  d.swing={model:'trend-break-pull-v1',since:t,before:Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,rows:a.ledger.length,closed:a.closed,fees:a.fees,funding:a.funding}]))};
  d.signalPolicy.model=d.swing.model;
  event(d,t,'双向波段更新 · 小时趋势过滤，放量突破或首次回踩确认');
 }
 if(!d.update23){
  d.update23={since:t,model:'swing-dec23',before:Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,closed:a.closed,rows:a.ledger.length}]))};
  Object.assign(d.signalPolicy,{shortMinVolume:SHORT_VOLUME,longProtect:'minute',shortProtect:'15m'});
  event(d,t,'波段更新 · 多单按分钟检查 1R，空单量比至少 '+SHORT_VOLUME+' 倍，独立记录取量结果');
 }
 gap(d,t);
 const counts=Object.values(d.accounts).map(a=>a.ledger.length);
 cycle(d,t,inds,px,rules,canEnter);
 Object.values(d.accounts).forEach((a,j)=>{
  for(const row of a.ledger.slice(counts[j]))event(d,t,names[a.kind]+' '+row[1]+' '+row[2]+' · '+row[8]);
 });
 const keep=tracked(d);
 for(const s of Object.keys(d.quotes))if(!keep.includes(s))delete d.quotes[s];
 for(const a of Object.values(d.accounts))for(const s of Object.keys(a.status))if(!keep.includes(s))delete a.status[s];
 for(const s of keep){
  const i=inds?.[s],p=px[s];
  d.quotes[s]={price:p,rate:marks[s].rate,min:rules[s].minimum,trend:i?.trend||0,atr:i?.atr||0,volumeRatio:i?.volumeRatio??null};
 }
 d.last=t;d.count++;d.message='';d.pid=0;
}
export function finish(d,t,reason){
 if(d.complete)return;
 t=Math.min(t,d.end);gap(d,t);
 const prices=Object.fromEntries(tracked(d).map(s=>[s,d.quotes[s].price]));
 for(const a of Object.values(d.accounts)){
  for(const s of Object.keys(a.positions))close(a,t,s,prices[s],'期末模拟结算');
  mark(a,t,prices,true);
  for(const s of pairs)a.status[s]='已结束';
 }
 Object.assign(d,{complete:true,reason,finished:t,message:'',pid:0});
 event(d,t,reason+'，按最后有效标记价及滑点结算');
}
