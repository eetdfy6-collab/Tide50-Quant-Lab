// Offline study only. One shared USDT paper ledger. No exchange endpoints or credentials.
export function createPaper(capital){
 const book={kind:'shared',cash:capital,eq:capital,opening:capital,high:capital,dd:0,fees:0,funding:0,positions:{},status:{},ledger:[],taken:{},realized:[],curve:[],wins:0,closed:0,losses:0};
 return {capital,accounts:{shared:book},rates:{},latest:{},events:[],largest:0,gaps:[],missed:0,complete:false,mode:'paper'};
}
export const H=3600000,DAY=24*H,SL=.0006,F=.0005,W=100;
export const pairs=['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT'];
export function ok(value,message='invalid data'){if(!value)throw Error(message)}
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
 ok(a.kind==='shared'&&i.side===d&&verifiesSize(q,entry),'模拟开仓金额异常');
 const stop=step(entry*(1-d*dist),r.tick,d>0),take=step(entry*(1+d*dist*2),r.tick,d<0);
 ok(stop>0&&(entry-stop)*d>0&&(take-entry)*d>0);
 a.entries=(a.entries||0)+1;a.cash-=fee;a.fees+=fee;a.taken[s]=i.bar;
 a.positions[s]={minuteProtect:d>0,entryType:i.entryType,volumeRatio:i.volumeRatio,edge:i.edge,signalBar:i.bar,rateRef:i.rateRef,rateTime:i.rateTime,qty:q,entry,notional:NOTIONAL,initialMargin:MARGIN,leverage:LEVERAGE,since:t,fee,fund:0,stop,take,dist,protected:false};
 a.ledger.push([t,s,d>0?'开多':'开空',q,entry,fee,0,null,(d>0?'做多':'做空')+' · '+i.setup,NOTIONAL,MARGIN,LEVERAGE,i.bar,i.edge,i.volumeRatio,i.rateRef,i.rateTime]);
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
 // Close before opening any symbol. All symbols share the available margin.
 ok(Object.keys(d.accounts).length===1&&d.accounts.shared.kind==='shared');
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
  const k=a.kind;
  for(const s of pairs){
   const i=inds?.[s],price=prices[s],r=rules[s];
   if(a.positions[s]){a.status[s]='管理持仓';continue}
   if(!i||!canEnter){a.status[s]='等待完整行情';continue}
   const side=i.side; if(side!==1&&side!==-1){a.status[s]=i.reason||'等待信号';continue}
   const held=Object.values(a.positions);
   const free=a.eq-held.reduce((n,v)=>n+v.initialMargin,0);
   const [q,dist]=sizing(k,free,price,i,r);
   const block=accounts.some(x=>x.positions[s])?'已有同币仓位':!q?'保证金或数量不符':held.length>=MAX_POSITIONS?'仓位已满':
    i.bar<=Math.max(d.switchAt,d.swing?.since||0,d.update23?.since||0)?'等待新收盘':i.bar<=(a.taken[s]||0)?'信号已用':t<i.bar||t-i.bar>=5*M?'信号已过期':
    Math.abs(price/i.close-1)>.005?'价格偏离':'';
   if(!block){
    const rate=d.latest[s];
    open(a,t,s,price,{...i,rateRef:rate.rate,rateTime:rate.t},r,q*side,dist);
    mark(a,t,prices);
    ok(Object.keys(a.positions).length<=MAX_POSITIONS && a.eq+1e-7 >= MARGIN*Object.keys(a.positions).length,'shared margin');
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
