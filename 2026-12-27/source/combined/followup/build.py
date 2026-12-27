from pathlib import Path
import hashlib,difflib
root=Path('followup');(root/'out').mkdir(exist_ok=True)
def gen(old,new,edits):
 a=b=Path(old).read_text('utf8')
 for k,v in edits:
  assert b.count(k)==1,k
  b=b.replace(k,v)
 for f,s in [(new,b),(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),old,new)))]:
  p=root/f
  if not p.exists():p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
 print(old,hashlib.sha256(a.encode()).hexdigest()[:16],new,hashlib.sha256(b.encode()).hexdigest()[:16])
for path in ['reference','A2']:
 gen(path+'/extraengine.mjs',path+'.mjs',[
 ("from './candidate.mjs'","from '../"+path+"/candidate.mjs'"),
 (" delete d.positions[s];note", """ if(p.kind==='breakout'||p.kind==='fast')d.lastFlat[s+p.d]=t;
 delete d.positions[s];note"""),
 ("   }else d.status[s]=enter(d,s,t,a,rules[s]);", """   }else{
    if(a.type.B==='breakout'||a.type.B==='fast'){
     const direction=a.code.B,stamp=d.lastFlat[s+direction],v=d.arm;
     const repeat=stamp!=null&&stamp>=a.bar-H&&stamp<=a.bar;
     const blocked=(v==='D'&&repeat)||(v==='H'&&a.crowded)||(v==='F'&&a.type.B==='fast')||(v==='B'&&a.type.B==='breakout');
     if(!d.diag.some(x=>x.signal===a.bar&&x.s===s))d.diag.push({signal:a.bar,s,at:t,d:direction,kind:a.type.B,repeat,blocked,stamp,high:a.high,low:a.low,close:a.close,risk:a.risk,crowded:a.crowded});
     if(blocked){d.used[s]=a.bar;continue}
    }
    d.status[s]=enter(d,s,t,a,rules[s]);
   }""")])
a=Path('extra.mjs').read_text('utf8')
gen('extra.mjs','study.mjs',[
 ("'./reference/origin.mjs'","'../reference/origin.mjs'"),("'./lab/src/strengthinput.mjs'","'../lab/src/strengthinput.mjs'"),
 ("'./reference/extraengine.mjs'","'./reference.mjs'"),("'./A2/extraengine.mjs'","'./A2.mjs'"),
 ("['Y','K','O']","['O','D','H','F','B']"),
 ("  if(t>lo)regime[s][group]++;","""  if(t>lo)regime[s][group]++;
  if((i.type.B==='fast'||i.type.B==='breakout')&&!(s==='BTCUSDT'&&d<0)){
   const cut=Math.floor((t-Q)/H)*H;
   const window=hr[s].filter(x=>x[0]+H<=cut).slice(-24);
   assert(window.length===24&&window.at(-1)[0]+H===cut);
   i.high=Math.max(...window.map(x=>x[2]));i.low=Math.min(...window.map(x=>x[3]));
   i.risk=Math.min(.02,Math.max(.008,2*i.atr/i.close));
   const room=d*((d>0?i.high:i.low)/i.close-1);
   i.crowded=room>0&&room<2*i.risk;
  }"""),
 ("variant:v,peerChange","variant:'O',arm:v,lastFlat:{},diag:[],peerChange"),
 ("const inds=maybe?select(v,plan.orig,quotes):plan.orig;","const inds=plan.orig;"),
 ("&&(v!=='F'||extra.origin==='breakout')",""),
 ("&&(n[0]==='O'||z.origin==='fast')","&&z.type==='retest'"),
 (" for(const a of d.orderLog){",""" for(const r of d.diag)data.diag.push({...meta,...r,at:cn(r.at),signal:cn(r.signal),stamp:r.stamp?cn(r.stamp):null});
 for(const a of d.orderLog){"""),
 ("const data={features:","const data={diag:[],features:"),
 ("const old=read('out/'+label","const old=read('out/extra_'+label"),
 ("['Y','Y2']","['O','O2']"),
 ("const output={features:data.features,gates:data.gates,delayed:data.delayed,","const output={diag:data.diag,"),
 ("path='out/extra_'+label","path='followup/out/'+label")])
