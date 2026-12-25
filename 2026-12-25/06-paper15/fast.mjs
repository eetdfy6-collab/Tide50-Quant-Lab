const ema=rows=>{const a=[rows[0][4]];for(const p of rows.slice(1))a.push(a.at(-1)+2/21*(p[4]-a.at(-1)));return a;};
export function early(r,h,ind){
 const d=ind.trend,atr=ind.atr,n=r.at(-1),prev=r.at(-2),range=n[2]-n[3],a=atr/n[4],m=ema(h);
 if(!d||ind.volumeRatio==null||ind.volumeRatio<3||a<.0025||a>.015||range<=0||range>3*atr)return null;
 if(d*(h.at(-1)[4]-m.at(-1))<=0||d*(m.at(-1)-m.at(-4))<=0||d*(n[4]-n[1])<=0)return null;
 const past=r.slice(-21,-1),edge=d>0?Math.max(...past.map(v=>v[2])):Math.min(...past.map(v=>v[3]));
 const shadow=d>0?n[2]-n[4]:n[4]-n[3];
 if(d*(prev[4]-edge)>0||d*(n[4]-edge)<.25*atr||shadow>.25*range)return null;
 return {side:d,edge};
}
