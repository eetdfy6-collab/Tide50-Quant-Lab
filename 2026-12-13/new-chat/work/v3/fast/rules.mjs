// Intraday paper experiment V3. Arrays contain closed mark-price bars, ascending.
export const RUN='tide50-paper-20261214-v3';
export const FROM=Date.parse('2026-12-14T00:00:00+08:00'), UNTIL=FROM+86400000;
export const models={breakout:'reclaim',base:'confirm'};
const minute=60000;
function extrema(rows){
 const h=Math.max(...rows.map(r=>r[2])),l=Math.min(...rows.map(r=>r[3]));
 return {h,l,mid:(h+l)/2};
}
function band(cs){
 const avg=cs.reduce((x,y)=>x+y,0)/cs.length;
 const sd=Math.sqrt(cs.reduce((x,y)=>x+(y-avg)**2,0)/cs.length);
 return {h:avg+2*sd,l:avg-2*sd,width:4*sd/avg};
}
function meanLine(cs,n){
 const a=[cs[0]];
 for(const p of cs.slice(1))a.push(a.at(-1)+(p-a.at(-1))*2/(n+1));
 return a;
}
export function evaluate(rows,hour,model,span){
 const last=rows.at(-1),prev=rows.at(-2),c=last[4],o=last[1];
 const cs=rows.map(r=>r[4]);
 let atr=0;
 for(let j=rows.length-14;j<rows.length;j++)atr+=Math.max(rows[j][2],cs[j-1])-Math.min(rows[j][3],cs[j-1]);
 atr/=14;
 const hh=extrema(hour.slice(-24));
 const level=(hour.at(-1)[4]-hh.mid)/Math.max(1e-12,hh.h-hh.l);
 const trend=level>.15?1:level<-.15?-1:0;
 const ret={bar:last[0]+span,span,close:c,trend,atr,model};
 const wait=reason=>({...ret,side:0,reason});
 const enter=(side,setup)=>({...ret,side,setup});
 const fast=span===5*minute;
 // Minimum room versus the estimated two-sided friction. Skip very large jumps.
 if(atr/c<(fast?.0022:.0033))return wait('波幅不足');
 if((last[2]-last[3])>3*atr||atr/c>(fast?.009:.015))return wait('波动异常');
 if(model.startsWith('edge-')){
  const hi=meanLine(hour.map(x=>x[4]),20),ema=meanLine(cs,20);
  const sign=Math.sign(hi.at(-1)-hi.at(-4));
  const b=extrema(rows.slice(-21,-1));
  const range=last[2]-last[3],body=Math.abs(c-o);
  if(model==='edge-wick'){
   const dir=last[3]<b.l&&c>b.l&&c>o?1:last[2]>b.h&&c<b.h&&c<o?-1:0;
   if(!dir||range<1.5*atr||dir*trend<0||dir*sign<0)return wait('等待顺势长影线');
   const wick=dir>0?o-last[3]:last[2]-o;
   if(wick<range*.5||dir*(b.mid-c)<.0066*c)return wait('回收空间不足');
   return enter(dir,'顺势长影线回收');
  }
  if(!trend||sign!==trend||trend*(hour.at(-1)[4]-hi.at(-1))<=0)return wait('等待小时趋势');
  const dir=trend;
  if(dir*(c-o)<=0||dir*(c-prev[4])<=0)return wait('等待顺势收盘');
  if(model==='edge-drive'){
   const edge=dir>0?b.h:b.l;
   if(dir*(c-edge)<=0||dir*(c-edge)>atr||body<1.2*atr||body<.7*range||body/c<.005)return wait('等待实体突破');
   if((b.h-b.l)>6*atr)return wait('等待整理');
   return enter(dir,'整理后放量程突破');
  }
  if(model==='edge-resume'){
   const avg=ema.at(-1);
   if(dir*(avg-ema.at(-7))<=0||dir*(c-avg)<=0||dir*(c-avg)>1.5*atr)return wait('等待均线回踩');
   if(dir*((dir>0?prev[3]:prev[2])-ema.at(-2))>0||dir*(c-(dir>0?prev[2]:prev[3]))<=0)return wait('等待回踩确认');
   if(rows.slice(-8,-2).some((r,j)=>dir*((dir>0?r[3]:r[2])-ema.at(j-8))<=0))return wait('等待新趋势');
   return enter(dir,'顺势首次回踩确认');
  }
  throw Error('unknown');
 }
 if(model.startsWith('fast-')){
  if(!trend)return wait('等待小时方向');
  const dir=trend,hrs=hour.map(r=>r[4]),ema=meanLine(hrs,20);
  if(dir*(hrs.at(-1)-ema.at(-1))<=0||dir*(ema.at(-1)-ema.at(-4))<=0)return wait('小时趋势未确认');
  if(atr/c<.0033)return wait('波幅不足以覆盖成本');
  if(dir*(c-o)<=0||dir*(c-prev[4])<=0)return wait('等待顺势收盘');
  const b=extrema(rows.slice(-22,-2)),edge=dir>0?b.h:b.l;
  const line=meanLine(cs,20),avg=line.at(-1);
  if(model==='fast-retest'){
   if((prev[4]-edge)*dir<=0||dir*(prev[1]-edge)>0)return wait('等待首次突破');
   const test=dir>0?last[3]:last[2];
   if((test-edge)*dir>.25*atr||(test-edge)*dir<-.5*atr||(c-edge)*dir>1.5*atr)return wait('等待回测突破位');
   return enter(dir,'顺势突破回测');
  }
  if(model==='fast-sweep'){
   const floor=dir>0?b.l:b.h,point=dir>0?prev[3]:prev[2];
   if((point-floor)*dir>=0||(prev[4]-floor)*dir<=0||dir*(c-(dir>0?prev[2]:prev[3]))<=0)return wait('等待顺势假突破确认');
   return enter(dir,'顺势假突破确认');
  }
  if(model==='fast-pull'){
   if(dir*(avg-line.at(-7))<=0||dir*(c-avg)<=0||dir*(c-avg)>1.5*atr)return wait('等待均线回踩');
   if(dir*((dir>0?prev[3]:prev[2])-line.at(-2))>0||dir*(c-(dir>0?prev[2]:prev[3]))<=0)return wait('等待回踩确认');
   if(rows.slice(-8,-2).some((r,j)=>dir*((dir>0?r[3]:r[2])-line.at(j-8))<=0))return wait('等待新趋势');
   return enter(dir,'顺势首次回踩确认');
  }
  if(model==='fast-range'){
   if(dir*(prev[4]-edge)<=0||dir*(prev[1]-edge)>0||dir*(c-edge)>1.5*atr)return wait('等待顺势突破确认');
   if(prev[2]-prev[3]>2*atr||b.h-b.l>5*atr)return wait('等待区间收窄');
   return enter(dir,'顺势窄幅突破');
  }
  throw Error('unknown fast model');
 }
 if(model==='band5'||model==='band15'){
  const b=band(cs.slice(-21,-1)),mid=(b.h+b.l)/2;
  const dir=prev[4]<b.l&&c>b.l&&c>o?1:prev[4]>b.h&&c<b.h&&c<o?-1:0;
  if(!dir)return wait('等待收回波动带');
  if((mid-c)*dir/c<.0088||dir*level<-.35)return wait('空间不足或逆趋势');
  return enter(dir,'波动带回归确认');
 }
 if(model==='washout'||model==='reject'){
  // First candle outside the previous range, then a confirmed close back in.
  const b=extrema(rows.slice(-22,-2));
  const dir=prev[4]<b.l&&c>b.l&&c>o?1:prev[4]>b.h&&c<b.h&&c<o?-1:0;
  if(!dir)return wait('等待突破失败确认');
  if((c-prev[4])*dir<.4*atr||dir*(b.mid-c)/c<(fast?.0088:.011))return wait('反弹力度或空间不足');
  if(dir*level<-.4)return wait('逆强趋势');
  return enter(dir,'突破失败回到区间');
 }
 if(model==='reclaim'){
  // Sweep of a 20-bar extreme followed by a close back inside the range.
  const b=extrema(rows.slice(-21,-1));
  const buy=last[3]<b.l&&c>b.l&&c>o&&c>b.l+atr*.15;
  const sell=last[2]>b.h&&c<b.h&&c<o&&c<b.h-atr*.15;
  if(!buy&&!sell)return wait('等待假突破回收');
  const side=buy?1:-1;
  if(side*level<-.35)return wait('逆强趋势');
  if((b.mid-c)*side<.0066*c)return wait('回归空间不足');
  return enter(side,'假突破回收');
 }
 if(!trend)return wait('小时区间中部');
 if(model==='pullback'){
  // First test of EMA20 after at least six bars fully away from it.
  const line=meanLine(cs,20),sign=trend;
  const touched=(r,v)=>sign>0?r[3]<=v:r[2]>=v;
  if(!touched(last,line.at(-1))||rows.slice(-7,-1).some((r,j)=>touched(r,line.at(j-7))))return wait('等待首次回踩');
  if((line.at(-1)-line.at(-7))*sign<=0||(c-line.at(-1))*sign<=0||(c-o)*sign<=0)return wait('回踩未确认');
  return enter(sign,'趋势首次回踩');
 }
 const prior=rows.slice(-22,-2);
 const b=extrema(prior);
 if(model==='confirm'){
  if((prev[4]-(trend>0?b.h:b.l))*trend<=0)return wait('等待通道突破');
  if((c-prev[4])*trend<=0||Math.abs(c-prev[4])>1.5*atr)return wait('等待二次确认');
  return enter(trend,'通道突破二次确认');
 }
 if(model!=='squeeze')throw Error('unexpected model');
 const bands=Array.from({length:11},(_,j)=>band(cs.slice(j,j+20)));
 const before=bands.at(-1);
 if(before.width>bands.map(v=>v.width).sort((a,b)=>a-b)[2])return wait('等待波幅收缩');
 const outside=band(cs.slice(-21,-1));
 if(cs.at(-3)>before.h||cs.at(-3)<before.l||(prev[4]-(trend>0?outside.h:outside.l))*trend<=0||
    (c-prev[4])*trend<=0)return wait('等待收缩突破确认');
 return enter(trend,'波幅收缩后突破');
}
export function derive(five,hour,choice=models){
 if(five.length!==100||hour.length<100)throw Error('历史行情不足');
 const step=5*minute,end=five.at(-1)[0]+step,close=Math.floor(end/(3*step))*3*step;
 if(hour.at(-1)[0]+3600000!==Math.floor(end/3600000)*3600000)throw Error('小时线时间错位');
 const bars=five.filter(x=>x[0]<close).slice(-96),q=[];
 for(let i=0;i<96;i+=3){
  const [a,b,c]=bars.slice(i,i+3);
  if(a[0]!==close-(96-i)*step||b[0]!==a[0]+step||c[0]!==b[0]+step)throw Error('5分钟线不连续');
  q.push([a[0],a[1],Math.max(a[2],b[2],c[2]),Math.min(a[3],b[3],c[3]),c[4]]);
 }
 return {breakout:evaluate(five,hour,choice.breakout,step),base:evaluate(q,hour,choice.base,step*3)};
}
