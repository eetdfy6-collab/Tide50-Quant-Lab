from init import *
import difflib
def rep(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def put(name,src,s):
 a=Path(src).read_text('utf8')
 store('sim/'+name,s.encode())
 store('sim/'+name+'.diff',''.join(difflib.unified_diff(a.splitlines(True),s.splitlines(True),src,'sim/'+name)).encode())
def get(n):return Path(n).read_text('utf8')
for name in ['inputs.mjs','source-signals.mjs','reference.mjs']:
 src='base/step2/'+name
 s=get(src).replace("'../archive/","'../base/archive/")
 if name=='inputs.mjs':
  s=rep(s,"path.dirname(fileURLToPath(import.meta.url)),'..'","path.dirname(fileURLToPath(import.meta.url)),'..','base'")
  s=rep(s,"export const may=","export const fresh=process.argv.includes('--new');\nexport const may=")
  s=rep(s,'reserve=may||','reserve=fresh||may||')
  s=rep(s,"begin=may?", "begin=fresh?Date.parse('2025-12-01T00:00:00+08:00'):may?")
  s=rep(s,"until=may?", "until=fresh?date('01-01'):may?")
  s=rep(s,"home,may?'may'", "home,fresh?'../new':may?'may'")
 if name=='source-signals.mjs':
  s=rep(s,'if(!test&&','if(!process.argv.includes("--new")&&!test&&')
 put(name,src,s)
src='base/archive/frozen/core/candidate.mjs'
s=rep(get(src),"if(s==='BTCUSDT'&&side<0){queue.set","if(s==='BTCUSDT'&&side<0&&a.type[mode]!=='range'){queue.set")
s=rep(s,"from './adaptive.mjs'", "from '../base/archive/frozen/core/adaptive.mjs'")
put('offers.mjs',src,s)
src='base/engine.mjs'
s=get(src)
s=rep(s,"from './archive/frozen/core/candidate.mjs'","from './offers.mjs'")
s=rep(s,"import {sig as normal, shortFrames} from './variants.mjs';","import {sig} from './range.mjs';")
s=rep(s,"'BJKLP'.includes(id)","['B','T','S','AT','AS','X','Y'].includes(id)")
s=rep(s,"const fast='KLP'.includes(id), step=fast?5*M:Q;\n const sig=fast?shortFrames:normal;", """const step=Q,small=['X','Y'].includes(id);
 const filters=new Map(),setups=new Set();
 const mark=(i,s,reason)=>{filters.set(s+'/'+i.bar,reason)};""")
s=rep(s,'if(base&&!p.protected){','if(!p.range&&base&&!p.protected){')
s=rep(s,"else if(base&&(i.qbar??bar)>p.time&&d*i.trend<0)","""else if(p.range&&bar===t&&bar>p.time&&d*(i.close-p.edge)<0)close(p,raw,t,'OUT');
    else if(!p.range&&base&&(i.qbar??bar)>p.time&&d*i.trend<0)""")
s=rep(s,"if(Math.abs(px/i.close-1)>.005)continue;", """const range=kind==='range';
   if(range){
    mark(i,s,'price');
    if(d*(px-edge)<=0||d*(px-i.box.mid)>=0)continue;
   }
   if(Math.abs(px/i.close-1)>.005)continue;""")
s=rep(s,'const dist=Math.min','let dist=Math.min')
s=rep(s,'const stop=(d>0?', 'let stop=(d>0?')
s=rep(s,'const take=(d>0?', 'let take=(d>0?')
s=rep(s,'assert(N<=budget+1e-6',"""const goal=range&&small?0:Math.max(4,.8*N/lev);
   let expected=0;
   if(range){
    stop=(d>0?Math.floor:Math.ceil)((edge-d*.25*i.atr)/r.tick)*r.tick;
    take=(d>0?Math.ceil:Math.floor)((d>0?i.box.high:i.box.low)/r.tick)*r.tick;
    dist=d*(entry-stop)/entry;
    if(dist<=0||dist>.02){mark(i,s,'stop');continue}
    if(d*(take-entry)+1e-10<2*dist*entry){mark(i,s,'room');continue}
    const exit=take*(1-d*sl);
    expected=q*(exit-entry)-(N+Math.abs(q)*exit)*fee;
    if(expected<=0){mark(i,s,'friction');continue}
    if(expected<goal){mark(i,s,'goal');continue}
    mark(i,s,'opened');
   }
   assert(N<=budget+1e-6""")
s=rep(s,"fund:0,goal:Math.max(4,.8*N/lev),","fund:0,goal,range,expected,box:range?i.box:null,")
s=rep(s,"target:p.lock||0,entry:p.entry","expected:p.expected,box:p.box,target:p.lock||0,entry:p.entry")
s=rep(s,"due+=want.length;","due+=want.length;for(const s of want)if(ind[s].type[id]==='range')setups.add(s+'/'+bar);")
s=rep(s,"return {stat,trades,dayEq};","""const counts={};
 for(const key of setups){const reason=filters.get(key)||'busy';counts[reason]=(counts[reason]||0)+1}
 assert((counts.opened||0)===trades.filter(z=>z.kind==='range').length||breach);
 return {stat,trades,dayEq,counts};""")
put('engine.mjs',src,s)
print('PASS replay source',sha(get(src).encode()),'range',sha(s.encode()))
