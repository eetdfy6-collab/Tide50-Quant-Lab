// Tide50 · paper simulation only. All timestamps are integer UTC milliseconds.
export const H=3600000,DAY=24*H,SL=.0006,F=.0005,W=336;
export const pairs=['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT'];
export const names={breakout:'5分钟短线',base:'15分钟波段'};
export const digest='d2933a61477a4bd2cc723454027f78189984f4998177f029962822c1acd9e9e8';
export function ok(value,message='invalid data'){if(!value)throw Error(message)}
export function check(d,now){
 ok(d.mode==='paper' && d.venue==='OKX' && !d.complete && d.start>=1797100225992 && d.start<1797186700000 && d.end===d.start+15*DAY,'仅接受本次未结束的 15 天模拟盘');
 ok(d.start<=d.last && d.last<=now+10000 && now<d.end,'账本时钟或期限异常');
 ok(Object.keys(d.accounts).length===2 && d.count>0);
 for(const k of Object.keys(names)){
  const a=d.accounts[k];ok(a.kind===k && Number.isFinite(a.eq) && a.eq>0 && Number.isFinite(a.cash));
  ok(Object.keys(a.positions).every(s=>pairs.includes(s)));
  ok(a.closed===a.realized.length && a.ledger.length===2*a.closed+Object.keys(a.positions).length);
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
function ema(ar,n){let a=ar[0];for(const p of ar.slice(1))a+=(p-a)*2/(n+1);return a}
export const M=60000, FIVE=5*M;
export function momentum(rows,confirm,span){
 const quick=span===FIVE, n=quick?6:8, last=rows.at(-1), c=last[4];
 ok(rows.length>=32 && confirm.length>=32 && [FIVE,3*FIVE].includes(span));
 const cs=rows.map(r=>r[4]), higher=confirm.map(r=>r[4]);
 const fast=ema(cs,8),slow=ema(cs,21),prev=ema(cs.slice(0,-1),8);
 const trend=Math.sign(ema(higher,8)-ema(higher,21));
 let atr=0;
 for(let j=rows.length-14;j<rows.length;j++)atr+=Math.max(rows[j][2],cs[j-1])-Math.min(rows[j][3],cs[j-1]);
 atr/=14;
 const look=rows.slice(-n-1,-1);
 const cross=trend>0?cs.at(-2)<=prev&&c>fast:cs.at(-2)>=prev&&c<fast;
 const br=trend>0?c>Math.max(...look.map(r=>r[2])):c<Math.min(...look.map(r=>r[3]));
 const reason=!trend||trend*(fast-slow)<=0?'趋势未同步':
  atr/c<(quick?.002:.0018)?'波动偏低':
  trend*(c-last[1])<=0||!(cross||br)?'等待突破或回踩':
  Math.abs(c-fast)>2.8*atr?'偏离均线过远':'';
 return {bar:last[0]+span,span,close:c,fast,slow,atr,trend,side:reason?0:trend,reason,setup:br?'区间突破':'回踩恢复'};
}
export function signals(five,hour){
 ok(five.length===100&&hour.length===W);
 const end=five.at(-1)[0]+FIVE, qEnd=Math.floor(end/(3*FIVE))*3*FIVE;
 ok(hour.at(-1)[0]+H===Math.floor(end/H)*H,'小时线时间错位');
 const bars=five.filter(r=>r[0]<qEnd).slice(-96);
 const q=[];
 for(let j=0;j<96;j+=3){
  const [a,b,c]=bars.slice(j,j+3);
  ok(a[0]===qEnd-(96-j)*FIVE&&b[0]===a[0]+FIVE&&c[0]===b[0]+FIVE,'5分钟线不连续');
  q.push([a[0],a[1],Math.max(a[2],b[2],c[2]),Math.min(a[3],b[3],c[3]),c[4]]);
 }
 const breakout=momentum(five,q,FIVE),base=momentum(q,hour.slice(-100),3*FIVE);
 if(breakout.side&&breakout.side!==base.trend){breakout.side=0;breakout.reason='等待小时确认'}
 return {breakout,base};
}
export function sizing(kind,eq,px,i,r){
 const base=kind==='base',dist=base?Math.max(.008,Math.min(.02,2*i.atr/i.close)):Math.max(.006,Math.min(.012,1.8*i.atr/i.close));
 const cap=base?Math.min(7.5,eq*.15,eq*.004/(dist+2*F+2*SL)):Math.min(10,eq*.2,eq*.002/(dist+2*F+2*SL));
 let q=step(Math.max(0,cap)/px,r.step);
 if(q<r.minqty||q>r.maxqty||q*px<r.minimum*1.005)q=0;
 return [q,dist];
}
function mark(a,t,px,record=false){
 const v=a.eq=a.cash+Object.entries(a.positions).reduce((sum,[s,p])=>sum+p.qty*(px[s]-p.entry),0);
 ok(Number.isFinite(v));const day=Math.floor((t+8*H)/DAY);
 if(day!==a.day)Object.assign(a,{day,opening:v,brake:false,entries:0});
 if(v<=.98*a.opening)a.brake=true;
 a.high=Math.max(a.high,v);a.dd=Math.max(a.dd,1-v/a.high);
 if(record){
  if(a.curve.length&&Math.floor(a.curve.at(-1)[0]/900000)===Math.floor(t/900000))a.curve.pop();
  a.curve.push([t,Number(v.toFixed(8))]);
 }
}
function open(a,t,s,price,i,r,q,dist){
 const d=q>0?1:-1,entry=price*(1+d*SL),fee=entry*Math.abs(q)*F;
 const stop=step(entry*(1-d*dist),r.tick,d>0),take=step(entry*(1+d*dist*2),r.tick,d<0);
 ok(stop>0&&(entry-stop)*d>0&&(take-entry)*d>0);
 a.entries=(a.entries||0)+1;a.cash-=fee;a.fees+=fee;a.taken[s]=i.bar;
 a.positions[s]={qty:q,entry,since:t,fee,fund:0,stop,take,dist,protected:false};
 a.ledger.push([t,s,d>0?'开多':'开空',q,entry,fee,0,null,names[a.kind]+' · '+i.setup]);
}
function close(a,t,s,px,why){
 const p=a.positions[s],q=p.qty,fill=px*(1-Math.sign(q)*SL),fee=Math.abs(q)*fill*F;
 delete a.positions[s];
 const pnl=q*(fill-p.entry)-fee,net=pnl-p.fee+p.fund;
 a.fees+=fee;a.cash+=pnl;a.closed++;a.wins+=Number(net>0);a.losses=net<0?a.losses+1:0;
 if(a.losses>=(a.kind==='base'?3:2)){a.rest=t+4*H;a.losses=0}
 a.cool[s]=t+(a.kind==='base'?60:45)*M;a.realized.push([p.since,t,s,q]);
 a.ledger.push([t,s,q>0?'平多':'平空',q,fill,fee,p.fund,net,why]);
}
function exit(a,p,i,px,r,t){
 const d=Math.sign(p.qty);
 if(i&&!p.protected&&i.bar>p.since&&(i.close/p.entry-1)*d>=p.dist){
  const stop=step(p.entry*(1+d*.0025),r.tick,d>0);
  if((stop-p.stop)*d>0)Object.assign(p,{stop,protected:true});
 }
 if((px-p.stop)*d<=0)return p.protected?'移动保护':'止损';
 if((px-p.take)*d>=0)return '止盈';
 if(i&&(i.fast-i.slow)*d<=0)return '趋势反转';
 if(t-p.since>=(a.kind==='base'?8*H:90*M))return '持仓超时';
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
  const [q,dist]=sizing(k,a.eq,p,i,r);
  const block=a.positions[s]?'管理持仓':a.brake?'日亏损暂停':a.rest>t?'连亏暂停':a.cool[s]>t?'冷却中':
   a.entries>=(k==='base'?4:5)?'已达日上限':!q?'低于下单门槛':!i.side?i.reason:Object.keys(a.positions).length>=2?'仓位已满':
   i.bar<=switchAt?'等待新收盘':i.bar<=(a.taken[s]||0)?'信号已用':t<i.bar||t-i.bar>=(k==='base'?5:3)*M?'信号已过期':Math.abs(p/i.close-1)>(k==='base'?.005:.003)?'价格偏离':'';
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
  if(inds)for(const i of Object.values(inds[s]))ok(m.ts>=i.bar&&t>=i.bar&&t<i.bar+i.span,'信号时间错位');
  px[s]=m.price;
 }
 if(inds&&!d.switchAt){
  ok(Object.values(d.accounts).every(a=>!Object.keys(a.positions).length&&!a.ledger.length),'切换前需复核已有成交');
  d.switchAt=t;d.version='intraday-v2';
  d.baseline=Object.fromEntries(Object.entries(d.accounts).map(([k,a])=>[k,{eq:a.eq,closed:a.closed}]));
  event(d,t,'切换为 5 分钟短线和 15 分钟波段，保留原账本及到期时间');
 }
 gap(d,t);
 for(const a of Object.values(d.accounts)){
  const n=a.ledger.length;
  cycle(a,t,inds,px,rules,d.switchAt);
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
