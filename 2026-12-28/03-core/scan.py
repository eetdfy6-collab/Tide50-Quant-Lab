from pathlib import Path
import sys,subprocess as sp
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
z=(p/'run.mjs').read_text(encoding='utf8')
z=z[:z.index('if(label===\'main\')')]+"""
const q=read(new URL('./'+label+'.json',import.meta.url));
const ts=s=>Date.parse(s.replace(' ','T')+':00+08:00');
const rows={};
for(const z of q.trades.filter(t=>['LGguard','LGguard2'].includes(t.n))){
 for(const buffer of [.005,.0025]){
 const lim=z.stop*(1-z.d*buffer);
 for(let t=ts(z.entry);t<ts(z.exit);t+=M){
  const bar=x[z.s].tick.get(t);
  if(z.d*(bar[z.d===1?3:2]-lim)>0)continue;
  const key=z.s+'_'+t;
  rows[key]??={date:cn(t),s:z.s.slice(0,3),t,bar,hits:[]};
  rows[key].hits.push({g:z.g,n:z.n,signal:z.signal,why:z.why,buffer,lim,exit:z.exit,stop:z.stop});
  break;
 }
 }
}
fs.writeFileSync(new URL('./events_'+label+'.json',import.meta.url),JSON.stringify(rows));
console.log('events',label,Object.values(rows).map(a=>[a.date,a.s,Math.max(...a.hits.map(k=>k.buffer)),a.hits[0].why]));
"""
(p/'scan.mjs').write_text(z,encoding='utf8')
for tag in ['carry','y23','y24','winter']:
 sp.run(['node','--max-old-space-size=5500',str(p/'scan.mjs'),'all','--'+tag,'--'+dict(y23='jan',y24='janfeb',winter='winter').get(tag,'fresh')],cwd=lab,check=True)
