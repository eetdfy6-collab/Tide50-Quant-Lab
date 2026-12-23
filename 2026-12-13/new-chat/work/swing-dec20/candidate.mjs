// Tide50 independent paper ledgers. No orders, keys or account API.
export const RUN='tide50-paper-20261220-v4';
export const FROM=Date.parse('2026-12-20T00:00:00+08:00');
export const UNTIL=1798489789485; // preserve the exact second-round deadline
export const SPAN=900000;
export const MIN_VOLUME=1.5;
function ema(rows){
 const v=[rows[0][4]];
 for(const r of rows.slice(1))v.push(v.at(-1)+(r[4]-v.at(-1))*2/21);
 return v;
}
export function derive(rows,hour,volumes,variant='C'){
 if(rows.length!==32||hour.length!==100)throw Error('历史标记价不足');
 const last=rows.at(-1),prev=rows.at(-2),close=last[4],bar=last[0]+SPAN;
 if(bar%SPAN||hour.at(-1)[0]+3600000!==Math.floor(bar/3600000)*3600000)throw Error('小时线时间错位');
 if(rows.some((r,j)=>r[0]!==bar-(32-j)*SPAN))throw Error('15分钟线不连续');
 const h=hour.slice(-24),hi=Math.max(...h.map(r=>r[2])),lo=Math.min(...h.map(r=>r[3]));
 const level=(hour.at(-1)[4]-(hi+lo)/2)/Math.max(1e-12,hi-lo);
 const trend=level>.15?1:level<-.15?-1:0;
 let atr=0;
 for(let j=18;j<32;j++)atr+=Math.max(rows[j][2],rows[j-1][4])-Math.min(rows[j][3],rows[j-1][4]);
 atr/=14;
 const band=rows.slice(-22,-2),edge=trend>0?Math.max(...band.map(r=>r[2])):Math.min(...band.map(r=>r[3]));
 let volumeRatio=null;
 if(volumes?.length===21&&volumes.every((r,j)=>r[0]===bar-(21-j)*SPAN&&Number.isFinite(r[1])&&r[1]>=0)){
  const vs=volumes.slice(0,20).map(r=>r[1]).sort((a,b)=>a-b),median=(vs[9]+vs[10])/2;
  if(median>0)volumeRatio=volumes[20][1]/median;
 }
 const info={bar,span:SPAN,close,trend,atr,edge,volumeRatio};
 const wait=reason=>({...info,side:0,reason});
 if(atr/close<.0033)return wait('波幅不足');
 if(last[2]-last[3]>3*atr||atr/close>.015)return wait('波动异常');
 if(!trend)return wait('小时区间中部');
 const breakout=(prev[4]-edge)*trend>0&&(close-prev[4])*trend>0&&Math.abs(close-prev[4])<=1.5*atr;
 const filter=variant!=='A'&&variant!=='E';
 const ma=ema(hour),line=ema(rows);
 const aligned=trend*(ma.at(-1)-ma.at(-4))>0&&trend*(hour.at(-1)[4]-ma.at(-1))>0;
 if(filter&&!aligned)return wait('等待小时趋势一致');
 const touch=(r,v)=>trend*((trend>0?r[3]:r[2])-v)<=0;
 const pivot=trend>0?prev[2]:prev[3];
 const pullback=['C','D'].includes(variant)&&touch(prev,line.at(-2))&&
  rows.slice(-8,-2).every((r,j)=>!touch(r,line.at(j-8)))&&
  trend*(line.at(-1)-line.at(-7))>0&&trend*(close-pivot)>0&&
  trend*(close-line.at(-1))>0&&trend*(close-line.at(-1))<=1.5*atr&&trend*(close-last[1])>0;
 if(!breakout&&!pullback)return wait((prev[4]-edge)*trend<=0?'等待通道突破':'等待二次确认');
 if(!breakout)info.edge=pivot;
 if(volumeRatio==null)return {...wait('等待成交量'),needsVolume:true};
 if(volumeRatio<MIN_VOLUME)return wait('量比不足 '+volumeRatio.toFixed(2));
 return {...info,side:trend,setup:(breakout?'通道确认':'首次回踩确认')+' · 量比 '+volumeRatio.toFixed(2)};
}
