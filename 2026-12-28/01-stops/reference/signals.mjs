import {H, pairs, LEVERAGE, ok, SPAN} from './engine.mjs';
import {derive} from './candidate.mjs';
import {early} from './fast.mjs';
function efficiency(hours){
 const closes=hours.slice(-25).map(r=>r[4]);
 const total=closes.slice(1).reduce((v,x,j)=>v+Math.abs(x-closes[j]),0);
 return total?Math.abs(closes.at(-1)-closes[0])/total:0;
}
export function pricePlan(rows,hour){
 const shape=derive(rows,hour,null);
 // Probe geometry only. A placeholder ratio cannot be used for confirmation or entry.
 const fast=early(rows,hour,{...shape,volumeRatio:3});
 return {rows,trend:shape.trend,needed:!!(shape.needsVolume||fast)};
}
export function resolveSignal(s,plan,hours,volume,peerTrend,waiting,allowed=true){
 const rows=plan.rows,i=derive(rows,hours,volume),z=rows.at(-1),er=efficiency(hours),t=i.bar;
 const f={s,bar:t,t,close:i.close,reference:i.close,atr:i.atr,trend:i.trend,er,v:i.volumeRatio,code:{},type:{},start:{},edges:{},reason:i.reason||''};
 if(!allowed){delete waiting[s];f.reason='等待新收盘';return f}
 if(plan.needed&&i.volumeRatio==null){delete waiting[s];f.reason='量能未确认';return f}
 const e=!i.side?early(rows,hours,i):null;
 const fast=e&&e.side===peerTrend;
 const d=i.side||(fast?e.side:0),edge=fast?e.edge:i.edge,kind=fast?'fast':i.entryType;
 const put=(side,why,b,origin)=>{f.code.B=side;f.type.B=why;f.start.B=origin;f.edges.B=b;f.reason='信号确认'};
 const delay=d&&!(s==='BTCUSDT'&&d<0)&&kind!=='pullback'&&er<.30;
 if(d&&!delay){put(d,kind,edge,t);delete waiting[s];return f}
 const w=waiting[s];
 if(w){
  if(t-w.time>4*SPAN||w.dir*(f.close-w.edge)<=0||f.trend*w.dir<0)delete waiting[s];
  else if(w.dir*(z[w.dir>0?3:2]-w.edge)<=.25*w.atr){f.origin=w.origin;put(w.dir,'retest',w.edge,w.time);delete waiting[s]}
  else if(t-w.time>=4*SPAN)delete waiting[s];
 }
 if(delay&&!waiting[s]&&!f.code.B)waiting[s]={edge,dir:d,time:t,atr:f.atr,origin:kind};
 if(waiting[s])f.reason='等待回踩';
 return f;
}
