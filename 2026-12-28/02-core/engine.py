from pathlib import Path
import sys,subprocess as sp,json,re,os
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
names=['LG','LGback','LGtwice','LGdirect','LGfirst','LGhold','LGsolo','LGcap','LGalign','LGday','LGbreak','LGdrive','LGflex','LGfree','LGboth','LGnodir','LGnoeth','LGupturn','LGsnap','LGholdhi','LGguard','LGcheck','LGshield']
def edit(s,k,v):
 assert s.count(k)==1,(k,s.count(k));return s.replace(k,v)
def read(file):
 s=(lab/'range27'/file).read_text(encoding='utf-8-sig')
 return s.replace("from '../","from '"+lab.as_uri()+"/")
for f in ['shortBase.mjs','shortDouble.mjs']:
 y=read(f)
 key="if(Object.keys(d.positions).length>=2)return '已有两仓';"
 y=edit(y,key,key+"""
 if(['solo','shield'].includes(d.tag)&&Object.values(d.positions).some(p=>p.d===dir)){d.used[s]=i.bar;return '同向已有仓';}
 """)
 key='const margin=N/LEVERAGE,fee=N*F,goal=Math.max(4,.8*margin);'
 y=edit(y,key,key+"""
 // Budget uses the stated stop, estimated exit slippage and both commissions. No gap or funding known in advance.
 const riskExit=stop*(1-dir*SL);
 if(d.tag==='cap'&&fee+Math.abs(q)*riskExit*F-q*(riskExit-entry)>.05*eq){d.used[s]=i.bar;return '计划风险超限';}
 """)
 key='for(const [s,p] of queue)if(t-p.bar>=H)queue.delete(s);'
 y=edit(y,key,key+"""
 if(inds&&['back','twice','both','check'].includes(d.tag))for(const [s,p] of queue){
  const i=inds[s];ok(s==='BTCUSDT'&&p.code.B===-1);
  if(i.bar<=p.bar||i.bar===p.checked)continue;
  const fails=(i.close>=p.edges.B)?(p.fails||0)+1:0;
  if(fails>=(d.tag==='twice'?2:1)){
   queue.delete(s);d.cancelled.push({s,original:p.bar,edge:p.edges.B,close:i.close,time:t,fails});
  }else queue.set(s,{...p,checked:i.bar,fails});
 }
 """)
 y=edit(y,"const held=dir*(last-edge)>0;","""const held=dir*(last-edge)>0&&(!['hold','guard','check','shield'].includes(d.tag)||[1,2,3,4,5].every(j=>dir*(d.closedPrice(s,t-j*M)-edge)>0));""")
 y=edit(y,'if(t<a.bar+SPAN+M){',"if(d.tag!=='first'&&t<a.bar+SPAN+M){")
 key="const a=inds[s],v=d.arm;"
 y=edit(y,key,key+"""
  if(a.code.B===1&&['breakout','fast'].includes(a.type.B)){
    if(d.tag==='break'&&a.type.B==='breakout')return true;
    if(['drive','both'].includes(d.tag)&&a.type.B==='fast')return a.mom&&a.peer;
  }
 """)
 y=edit(y,"if((kind==='breakout'||kind==='fast')","if((['breakout','fast','upturn','snap','holdhi'].includes(kind))")
 y=edit(y,'d.dd=Math.max(d.dd,1-eq/d.peak);',"""d.dd=Math.max(d.dd,1-eq/d.peak);
 if(d.obs){
  const a=d.obs,ps=Object.values(d.positions);
  if(t<d.firstEnd)a.firstLow=Math.min(a.firstLow,eq);
  if(ps.length>0){
   const total=ps.reduce((n,b)=>n+Math.abs(b.q)*d.quotes[b.s].price,0);
   const side=ps.reduce((n,b)=>n+b.q*d.quotes[b.s].price,0);
   const same=ps.length>1&&ps[0].d===ps[1].d;
   if(same)a.same=true;
   for(const j of [.01,.03,.05,.10]){
     const lost=j*Math.abs(side);
     const needShock=(total-j*Math.abs(side))*(.004+F);
     const hit=100*lost/eq, gap=Math.max(0,lost+needShock-eq);
     let b=a[j]??={maxPct:0,worstGap:0,lowReserve:Infinity};
     b.maxPct=Math.max(b.maxPct,hit);b.worstGap=Math.max(b.worstGap,gap);b.lowReserve=Math.min(b.lowReserve,eq-lost-needShock);
   }
  }
 }""")
 (p/f).write_text(y,encoding='utf8')
z=read('skip.mjs')
z=edit(z,"intervals.push(['carry',begin,dt('2026-12-01')]);","""assert(until>=dt('2026-12-26'));intervals.push(['carry',begin,dt('2026-12-01')],['y25',begin,dt('2026-01-01')],['y26',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),dt('2026-12-26')]);""")
z=edit(z,"['LG','LGB','LGR','LGM','LGD','LGN']",json.dumps(names))
z=edit(z,"d.rangeMode=n.replace('2','').slice(2);","d.rangeMode='';d.tag=n.replace(/2$/,'').slice(2);d.cancelled=[];if(d.tag==='direct')d.variant='I';")
z=edit(z,"if(kind==='fast'){","""const tag=n.replace(/2$/,'').slice(2);
 if(tag==='align')yes=normal&&z.d96*dir>0;
 if(tag==='nodir')yes=normal;
 if(['day','guard','check','shield'].includes(tag))yes=yes&&z.d24*dir>=0;
 if(tag==='flex')yes=yes||z.d96*dir>0;
 if(tag==='free')yes=z.d96*dir>=0;
 if(kind==='fast'&&dir<0){""")
z=edit(z,"['pullback','tap','retest'].includes(kind)","['pullback','tap','retest','fast','breakout','upturn','snap','holdhi'].includes(kind)")
z=edit(z,'data.accounts.push({...meta,count:',"data.accounts.push({...meta,cancelled:d.cancelled,count:")
z=edit(z,'trial(...batch);'," {console.log('running',batch[0],new Date().toISOString());trial(...batch);}")
z=edit(z,"if(n[1]==='C'||n[1]==='G'&&hist.length","if(n[1]==='C'||tag!=='noeth'&&n[1]==='G'&&hist.length")
z=edit(z,'d.cancelled=[];',"""d.cancelled=[];d.obs={firstLow:100,same:false};let a=new Date(lo+8*H);d.firstEnd=Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1)-8*H;""")
z=edit(z,'cancelled:d.cancelled,count:',"obs:d.obs,cancelled:d.cancelled,count:")
z=edit(z,'return {orig,signal:pairs.some(s=>orig[s].code.B)};',"""
 const extras={};
 for(const s of pairs){
  const i=orig[s];
  if(t<=lo||i.code.B||i.trend<0||!(i.atr/i.close>=.0025&&i.atr/i.close<=.015))continue;
  const q=plans[s].rows,l=q.at(-1),b=q.at(-2),x0=q.slice(-22,-2);
  if(l[4]<=l[1]||l[4]<=b[2])continue;
  assert(l[0]+Q===t&&b[0]+Q===l[0]&&x0.length===20);
  const high=Math.max(...x0.map(z=>z[2])),low=Math.min(...x0.map(z=>z[3])),avg=x0.reduce((a,z)=>a+z[4],0)/20;
  const flags={};
  if(i.trend>0&&b[3]<=avg&&b[4]>=avg&&b[4]<b[1])flags.upturn=avg;
  if(b[3]<low&&b[4]>=low)flags.snap=low;
  if(b[4]>high&&l[3]>=high)flags.holdhi=high;
  for(const [k,edge] of Object.entries(flags)){
   extras[k]??={...orig};extras[k][s]={...i,code:{B:1},type:{B:k},start:{B:t},edges:{B:edge}};
  }
 }
 return {orig,extras,signal:pairs.some(s=>orig[s].code.B)||Object.keys(extras).length>0};""")
z=edit(z,'const inds=plan.orig;','const inds=plan.extras[d.tag]||plan.orig;')
z=edit(z,"for(const [lo,hi] of read('fade/warm.json').dates){","for(const [lo,hi] of []){")
z=z[:z.index('if(compare)assert(data.matched')]+"""
assert(!data.orders.length);
fs.writeFileSync(new URL('./'+label+'.json',import.meta.url), JSON.stringify({accounts:data.accounts,trades:data.trades}));
console.log('ok',label,data.accounts.length,data.trades.length,new Date().toISOString());
"""
(p/'run.mjs').write_text(z,encoding='utf8')
if __name__=='__main__':
 for tag in (sys.argv[2:] or ['carry','y23','y24','winter']):
  sp.run(['node','--max-old-space-size=5500',str(p/'run.mjs'),'all','--'+tag,'--'+dict(y23='jan',y24='janfeb',winter='winter').get(tag,'fresh')],cwd=lab,check=True)

