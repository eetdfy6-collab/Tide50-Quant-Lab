// Tide50 · paper simulation only. All timestamps are integer UTC milliseconds.
export const H=3600000,DAY=24*H,SL=.0006,F=.0005,W=336;
export const pairs=['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT'];
export const names={breakout:'顺势突破',base:'原版均线'};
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
export function signal(rows){
 ok(rows.length===W);
 const cs=rows.map(r=>r[4]),closes=cs.slice(-180),c=cs.at(-1);
 let a=closes[0],b=a,old;
 for(const p of closes.slice(1)){old=a-b;a+=(p-a)*2/21;b+=(p-b)*2/61}
 const four=rows.filter(r=>(r[0]+H)%(4*H)===0).map(r=>r[4]);
 const f=ema(four,10),g=ema(four,30);
 let atr=0;
 for(let j=W-14;j<W;j++)atr+=Math.max(rows[j][2],cs[j-1])-Math.min(rows[j][3],cs[j-1]);
 const look=rows.slice(-25,-1);
 return {bar:rows.at(-1)[0]+H,close:c,fast:a,slow:b,h4:f>g?1:-1,atr:atr/14,
  base:old<=0&&a>b?1:old>=0&&a<b?-1:0,
  breakout:f>g&&a>b&&c>Math.max(...look.map(r=>r[2]))?1:f<g&&a<b&&c<Math.min(...look.map(r=>r[3]))?-1:0};
}
export function sizing(kind,eq,px,i,r){
 const base=kind==='base',dist=base?.015:Math.max(.012,Math.min(.035,1.8*i.atr/i.close));
 const cap=base?Math.min(150,eq*.15):Math.min(12.5,eq*.25,eq*.004/(dist+2*F+2*SL));
 let q=step(Math.max(0,cap)/px,r.step);
 if(q<r.minqty||q>r.maxqty||q*px<r.minimum*1.005)q=0;
 return [q,dist];
}
function mark(a,t,px,record=false){
 const v=a.eq=a.cash+Object.entries(a.positions).reduce((sum,[s,p])=>sum+p.qty*(px[s]-p.entry),0);
 ok(Number.isFinite(v));const day=Math.floor(t/DAY);
 if(day!==a.day)Object.assign(a,{day,opening:v,brake:false});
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
 a.cash-=fee;a.fees+=fee;a.taken[s]=i.bar;
 a.positions[s]={qty:q,entry,since:t,fee,fund:0,stop,take,dist,protected:false};
 a.ledger.push([t,s,d>0?'开多':'开空',q,entry,fee,0,null,names[a.kind]]);
}
function close(a,t,s,px,why){
 const p=a.positions[s],q=p.qty,fill=px*(1-Math.sign(q)*SL),fee=Math.abs(q)*fill*F;
 delete a.positions[s];
 const pnl=q*(fill-p.entry)-fee,net=pnl-p.fee+p.fund;
 a.fees+=fee;a.cash+=pnl;a.closed++;a.wins+=Number(net>0);a.losses=net<0?a.losses+1:0;
 if(a.kind!=='base'&&a.losses>=3){a.rest=t+12*H;a.losses=0}
 a.cool[s]=t+6*H;a.realized.push([p.since,t,s,q]);
 a.ledger.push([t,s,q>0?'平多':'平空',q,fill,fee,p.fund,net,why]);
}
function exit(a,p,i,px,r){
 const d=Math.sign(p.qty);
 if(a.kind!=='base'&&!p.protected&&i.bar>p.since&&(i.close/p.entry-1)*d>=p.dist){
  const stop=step(p.entry*(1+d*.0025),r.tick,d>0);
  if((stop-p.stop)*d>0)Object.assign(p,{stop,protected:true});
 }
 if((px-p.stop)*d<=0)return p.protected?'移动保护':'止损';
 if((px-p.take)*d>=0)return '止盈';
 if((i.fast-i.slow)*d<=0)return '趋势反转';
 if(a.kind!=='base'&&i.bar-p.since>=48*H)return '持仓超时';
 return '';
}
export function cycle(a,t,inds,prices,rules){
 mark(a,t,prices);
 for(const [s,p] of Object.entries(a.positions)){
  const why=exit(a,p,inds[s],prices[s],rules[s]);if(why)close(a,t,s,prices[s],why);
 }
 mark(a,t,prices);
 for(const s of pairs){
  const i=inds[s],p=prices[s],r=rules[s],k=a.kind,[q,dist]=sizing(k,a.eq,p,i,r);
  const block=a.positions[s]?'管理持仓':a.brake?'日亏损暂停':a.rest>t?'连亏暂停':a.cool[s]>t?'冷却中':
   !q?'低于下单门槛':!i[k]?'等待信号':Object.keys(a.positions).length>=(k==='base'?3:2)?'仓位已满':
   i.bar<=(a.taken[s]||0)?'信号已用':t<i.bar||t-i.bar>=900000?'信号已过期':Math.abs(p/i.close-1)>.01?'价格偏离':'';
  if(!block){open(a,t,s,p,i,r,q*i[k],dist);mark(a,t,prices)}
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
  const m=marks[s],i=inds[s];ok(Math.abs(t-m.ts)<=30000&&m.ts>=i.bar&&t>=i.bar&&t<i.bar+H,'标记价格过期或时间错位');
  px[s]=m.price;
 }
 gap(d,t);
 for(const a of Object.values(d.accounts)){
  const n=a.ledger.length;
  cycle(a,t,inds,px,rules);
  for(const row of a.ledger.slice(n))event(d,t,names[a.kind]+' '+row[1]+' '+row[2]+' · '+row[8]);
 }
 for(const s of pairs){
  const i=inds[s],p=px[s];
  d.quotes[s]={price:p,rate:marks[s].rate,min:rules[s].minimum,h4:i.h4,atr:i.atr,trend:i.fast>i.slow?1:-1,
   size:sizing('breakout',d.accounts.breakout.eq,p,i,rules[s])[0]};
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
