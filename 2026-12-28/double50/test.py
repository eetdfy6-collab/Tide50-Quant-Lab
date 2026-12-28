from pathlib import Path
import subprocess as sp,sys,re
p=Path(__file__).resolve().parent;source=Path(sys.argv[1]);lab=Path(sys.argv[2])
def edit(s,old,new):
 assert s.count(old)==1,old;return s.replace(old,new)
for file in ['shortBase.mjs','shortDouble.mjs']:
 y=(source/file).read_text(encoding='utf-8-sig')
 y=edit(y,"'upturn','snap','holdhi'","'upturn','snap','holdhi','impulse','recross','restore','sync'")
 # only new setups enforce their own filters. All original entries and exits unchanged.
 y=edit(y,"}else if(dir===1){","}else if(dir===1&&!['impulse','recross','restore','sync'].includes(kind)){")
 y=edit(y,"if(kind!=='range'&&!d.pass(","if(!['range','impulse','recross','restore','sync'].includes(kind)&&!d.pass(")
 (p/file).write_text(y,encoding='utf8')
s=(source/'month.mjs').read_text(encoding='utf8')
s=re.sub('const runs=.*',"""const runs=['LGguard','LGimpulse','LGrecross','LGrestore','LGthree','LGsync','LGbothways'].flatMap(n=>[n,n+'2']);""",s)
# use prior 15m mark bars excluding signal, prior 1h & 24h only, delayed by at least 1 minute
a=s.index(' const extras={};');b=s.index(' return {orig,extras,signal:',a)
s=s[:a]+"""
 const extras={};
 for(const s of pairs){
  const i=orig[s];if(t<=lo||i.code.B)continue;
  const r=plans[s].rows,z=r.at(-1),b=r.at(-2),q= r.slice(-5,-1),ext=r.slice(-10,-2),peer=pairs.find(c=>c!==s);
  assert(z[0]+Q===t&&z[4]===i.close&&ext.length===8&&q.length===4);
  const a=i.atr,cl=z[4],ph=plans[peer].rows,day=hr[s].at(-24)[1],cprev=r.at(-5)[4];
  if(!a||a/cl<.0025||a/cl>.015)continue;
  const high=Math.max(...q.map(m=>m[2])),low=Math.min(...q.map(m=>m[3])),floor=Math.min(...ext.map(m=>m[3]));
  const bothUp=ph.at(-1)[4]>ph.at(-5)[4]&&cl>cprev;
  const bothDown=ph.at(-1)[4]<ph.at(-5)[4]&&cl<cprev;
  const mid=r.slice(-17,-1).reduce((n,m)=>n+m[4],0)/16;
  const emit=(k,kind,dir,edge)=>{
    if(extras[k]?.[s]&&extras[k][s]!==orig[s])return;
    extras[k]??={...orig};extras[k][s]={...i,code:{B:dir},type:{B:kind},start:{B:t},edges:{B:edge}};
  };
  const long=(kind,edge)=>{for(const k of [kind,'three','bothways'])emit(k,kind,1,edge)};
  if(cl>high&&bothUp&&cl>day&&z[4]-z[1]>=.5*a&&z[2]-cl<=.25*a)long('impulse',high);
  if(b[4]<=mid&&cl>mid&&cl>b[2]&&cl>day&&ph.at(-1)[4]>ph.at(-2)[4])long('recross',mid);
  if(b[3]<floor&&b[4]<=floor&&cl>floor&&cl>z[1]&&ph.at(-1)[4]>ph.at(-2)[4])long('restore',floor);
  if(cl>high&&bothUp)emit('sync','sync',1,high);
  if(cl<low&&bothDown&&s==='ETHUSDT')for(const k of ['sync','bothways'])emit(k,'sync',-1,low);
 }
""" +s[b:]
s=s.replace("if(label==='month')intervals.push(['last30',dt('2026-11-26'),dt('2026-12-26')]);","")
s=s.replace("console.log('running',batch[0],new Date().toISOString());","")
(p/'month.mjs').write_text(s,encoding='utf8')
for tag in (sys.argv[3:] or ['month','y24','y23']):
 sp.run(['node','--max-old-space-size=5500',str(p/'month.mjs'),'all','--'+tag,'--'+dict(y23='jan',y24='janfeb').get(tag,'fresh')],cwd=lab,check=True)
