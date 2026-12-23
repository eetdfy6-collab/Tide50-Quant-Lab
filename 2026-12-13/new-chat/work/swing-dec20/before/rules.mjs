// Tide50 independent paper ledgers. No orders, keys or account API.
export const RUN='tide50-paper-20261220-v4';
export const FROM=Date.parse('2026-12-20T00:00:00+08:00');
export const UNTIL=1798489789485; // preserve the exact second-round deadline
export const SPAN=900000;
export const MIN_VOLUME=1.5;
export function derive(rows,hour,volumes){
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
 if((prev[4]-edge)*trend<=0)return wait('等待通道突破');
 if((close-prev[4])*trend<=0||Math.abs(close-prev[4])>1.5*atr)return wait('等待二次确认');
 if(volumeRatio==null)return {...wait('等待成交量'),needsVolume:true};
 if(volumeRatio<MIN_VOLUME)return wait('量比不足 '+volumeRatio.toFixed(2));
 return {...info,side:trend,setup:'通道确认 · 量比 '+volumeRatio.toFixed(2)};
}
