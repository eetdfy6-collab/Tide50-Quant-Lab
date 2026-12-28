from pathlib import Path
import sys,json,re,subprocess as sp
p=Path(__file__).resolve().parent
def edit(s,k,v):
 assert s.count(k)==1,k;return s.replace(k,v)
def build(prev):
 for f in ['shortBase.mjs','shortDouble.mjs']:
  y=(prev/f).read_text(encoding='utf-8-sig')
  y=y.replace("'impulse','recross','restore','sync'","'impulse','recross','restore','sync','touch','release','renew'")
  (p/f).write_text(y,encoding='utf8')
 s=(prev/'month.mjs').read_text(encoding='utf8')
 s=re.sub('const runs=.*',"""const runs=['LGguard','LGimpulse','LGhigh','LGvolume','LGstrong','LGtouch','LGtouchvol','LGrelease','LGrenew','LGboth'].flatMap(n=>[n,n+'2']);""",s)
 a=s.index(' const extras={};');b=s.index(' return {orig,extras,signal:',a)
 s=s[:a]+"""
 const extras={};
 if(t>lo)for(const s of pairs){
  const i=orig[s],r=plans[s].rows,l=r.at(-1),q=r.slice(-5,-1),ph=plans[pairs.find(o=>o!==s)].rows;
  const cl=i.close,a=i.atr,day=hr[s].at(-24)[1],both=ph.at(-1)[4]>ph.at(-5)[4]&&cl>r.at(-5)[4];
  const wasOff=i.code.B===1&&['fast','breakout'].includes(i.type.B);
  assert(l[0]+Q===t&&l[4]===cl&&hr[s].at(-1)[0]+H<=t);
  if(i.code.B&&!wasOff||!a||a/cl<.0025||a/cl>.015)continue;
  function emit(n,kind,edge){
    if(extras[n]?.[s]&&extras[n][s]!==orig[s])return;
    extras[n]??={...orig};
    extras[n][s]={...i,code:{B:1},type:{B:kind},start:{B:t},edges:{B:edge}};
  }
  const hourHigh=Math.max(...q.map(z=>z[2]));
  const impulse=cl>hourHigh&&both&&cl>day&&cl-l[1]>=.5*a&&l[2]-cl<=.25*a;
  // high of 24 consecutive, completed hours prior to the signal bar, plus any completed 15 min remainder.
  const cut=Math.floor((t-Q)/H)*H;
  const window=hr[s].filter(z=>z[0]+H<=cut).slice(-24);
  assert(window.length===24&&window.at(-1)[0]+H===cut);
  const edge=Math.max(...window.map(z=>z[2]),...q.filter(z=>z[0]>=cut).map(z=>z[2]));
  const volume=u=>[0,5,10].reduce((m,k)=>m+x[s].v.get(u+k*M)[5],0);
  function ratio(u){
   const v=Array.from({length:20},(_,j)=>volume(u-Q-j*Q)).sort((a,b)=>a-b);
   return v[9]+v[10]>0?2*volume(u)/(v[9]+v[10]):0;
  }
  if(wasOff){
    if(cl>edge&&both&&ratio(t-Q)>=3)emit('release','release',edge);
    continue;
  }
  if(impulse){
    emit('impulse','impulse',hourHigh);
    const loud=ratio(t-Q)>=3;
    if(cl>edge)emit('high','impulse',hourHigh);
    if(loud)emit('volume','impulse',hourHigh);
    if(loud&&cl>edge){emit('strong','impulse',hourHigh);emit('both','impulse',hourHigh);}
  }
  if(i.trend>0&&cl>day&&both&&cl>hourHigh&&q[3][4]<q[0][1]&&ratio(t-Q)>=2){
   emit('renew','renew',hourHigh);emit('both','renew',hourHigh);
  }
  // First retest of the same frozen level after a qualifying breakout.
  if(!both||cl<=l[1]||cl<=day||t-lo<=Q)continue;
  for(let j=1;j<=4&&t-lo>j*Q;j++){
   const z=r.at(-1-j),stop=z[0],u=Math.floor(stop/H)*H;
   const past=hr[s].filter(w=>w[0]+H<=u).slice(-24);
   const level=Math.max(...past.map(k=>k[2]),...r.filter(k=>k[0]>=u&&k[0]<stop).map(k=>k[2]));
   if(z[4]<=level||z[1]>level||cl<=level||l[3]>level+.25*a||l[3]<level-.5*a)continue;
   if(r.some(k=>k[0]>stop&&k[0]<l[0]&&k[3]<=level+.25*a))continue;
   if(stop<lo)continue;
   emit('touch','touch',level);
   if(ratio(stop)>=3){emit('touchvol','touch',level);emit('both','touch',level);}
   break;
  }
 }
""" +s[b:]
 s=s.replace("if(label!=='miss')tests.push(","if(false)tests.push(")
 s=s.replace("decisions.push({...ctx,id,n,s,signal:cn(t),when:cn(when),dir,kind,...z,yes});","")
 s=edit(s,"for(const batch of intervals)if(['month','last30'].includes(batch[0])) {trial(...batch);}","for(const batch of intervals)if(batch[0]==='month'){trial(...batch);console.log('finished',cn(batch[1]));}")
 (p/'month.mjs').write_text(s,encoding='utf8')
def run(lab,tag):
 sp.run(['node','--max-old-space-size=5500',str(p/'month.mjs'),'all','--'+tag,'--'+dict(y23='jan',y24='janfeb').get(tag,'fresh')],cwd=lab,check=True)
if __name__=='__main__':
 build(Path(sys.argv[1]))
 for tag in sys.argv[3:] or ['y23','y24','month']:run(Path(sys.argv[2]),tag)
