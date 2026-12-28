from pathlib import Path
import sys,subprocess as sp
p=Path(__file__).resolve().parent
lab=Path(sys.argv[1]).resolve()
s=(p/'run.mjs').read_text(encoding='utf8').split("const compare=")[0]
s+="""
const rows=read(new URL('./carry.json',import.meta.url)).trades.filter(a=>a.n==='LG'&&['carry','recent'].includes(a.g)&&a.entry>='2026-10-01').sort((a,b)=>a.entry.localeCompare(b.entry));
const out={},jobs=read(new URL('./jobs.json',import.meta.url));
const ts=str=>Date.parse(str.replace(' ','T')+':00+08:00');
rows.forEach((z,k)=>{
 const j=jobs[k+2],s=z.s,b=x[s],u=ts(z.entry),start=ts(z.signal),tick=lots[s].tick;assert(j.u===u&&s.startsWith(j.s));
 const info=t=>{
  const hr=Array.from({length:100},(_,n)=>b.hour.get(Math.floor(t/H)*H-(100-n)*H));
  const plan=pricePlan(bars(b,t,Q,32),hr);
  return resolveSignal(s,plan,hr,null,0,{},false);
 };
 const i=info(start),ref=z.type==='retest'?b.m.get(u-2*M)[4]:i.close,dist=Math.min(.02,Math.max(.008,2*i.atr/ref));
 near(rounded(z.entryPrice*(1-z.d*dist),tick,z.d>0),z.stop);
 near(rounded(z.entryPrice*(1+2*z.d*dist),tick,z.d<0),z.take);
 const marks=[],fund=Object.fromEntries(b.f.filter(([t])=>t>u&&t<=u+12*H+M));let state;
 for(let t=u;t<=u+12*H+M;t+=M){
  if(t===u||t%Q===0)state=info(Math.floor(t/Q)*Q);
  const r=b.m.get(t);assert(r[0]===t);
  marks.push([t,...r.slice(1,5),b.tick.get(t)[1],state.bar,state.close,state.trend,fund[t]||0]);
 }
 out[j.name]={dist,tick,goal:z.goal,marks,fee:z.fee,fund:z.fund,exitPrice:z.exitPrice};
});
fs.writeFileSync(new URL('./paths.json',import.meta.url),JSON.stringify(out));console.log('paths OK',rows.length);
"""
(p/'dump.mjs').write_text(s,encoding='utf8')
sp.run(['node','--max-old-space-size=4900',str(p/'dump.mjs'),'all','--carry','--fresh'],cwd=lab,check=True)
