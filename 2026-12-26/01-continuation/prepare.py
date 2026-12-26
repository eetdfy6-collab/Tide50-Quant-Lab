from pathlib import Path
import os,sys,zipfile,hashlib,difflib
os.chdir(Path(__file__).resolve().parent)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(n,b):
 f=Path(n);f.parent.mkdir(exist_ok=True,parents=True)
 if '--save' in sys.argv and not f.exists():f.write_bytes(b)
 assert f.read_bytes()==b,n
if '--save' in sys.argv:
 src=Path(sys.argv[1])
 assert sha(src.read_bytes())=='118ff6d98cb5d07aaad4304eda5c1a480267658646d327f1fdc22be72381a797'
 with zipfile.ZipFile(src) as z:
  for row in z.read('SHA256SUMS').decode().splitlines():
   h,n=row.split('  ',1)
   if not(n.startswith('frozen/') or n in ('model.mjs','rules.mjs','checked-hist-stats.csv','checked-hist-orders.csv','checked-april-stats.csv','checked-march-stats.csv','checked-march-orders.csv','checked-april-orders.csv')):continue
   assert '..' not in n and not Path(n).is_absolute()
   b=z.read(n);assert sha(b)==h
   put('archive/'+n,b)
def rep(t,a,b):
 assert t.count(a)==1,a
 return t.replace(a,b)
def record(src,new,s):
 prev=Path(src).read_text(encoding='utf8')
 put(new,s.encode())
 put(new+'.diff',''.join(difflib.unified_diff(prev.splitlines(True),s.splitlines(True),src,new)).encode())
n='archive/frozen/inputs.mjs'
s=Path(n).read_text(encoding='utf8').replace("'core/","'archive/frozen/core/").replace("'./core/","'./archive/frozen/core/")
s=rep(s,"export const march=","export const reserve=process.argv.includes('--reserve');\nexport const march=")
s=rep(s,"begin=march?","begin=reserve?date('01-01'):march?")
s=rep(s,"until=march?","until=reserve?date('03-01'):march?")
s=rep(s,"path.join(home,march?'march':test?'april':","path.join(home,reserve?'hold':march?'archive/frozen/march':test?'archive/frozen/april':")
s=rep(s,"const end=test?","const end=reserve||test?")
s=rep(s,"if(t>=begin&&(t<end||test&&t===end))","if(t>=begin&&(t<end||(test||reserve)&&t===end))")
record(n,'inputs.mjs',s)
n='archive/frozen/signals.mjs'
s=Path(n).read_text(encoding='utf8').replace("'./core/","'./archive/frozen/core/")
s=rep(s,'if(!test)assert.equal(counts.A,346);',"if(!test&&!process.argv.includes('--reserve'))assert.equal(counts.A,346);")
record(n,'source-signals.mjs',s)
n='archive/rules.mjs'
s=Path(n).read_text(encoding='utf8').replace("'./frozen/signals.mjs'","'./source-signals.mjs'").replace("'./frozen/inputs.mjs'","'./inputs.mjs'")
record(n,'reference.mjs',s)
n='archive/model.mjs'
s=Path(n).read_text(encoding='utf8').replace("'./frozen/inputs.mjs'","'./inputs.mjs'").replace("'./frozen/core/","'./archive/frozen/core/")
s=rep(s,"import {sig} from './rules.mjs';","import {sig as normal, shortFrames} from './variants.mjs';")
s=rep(s,"const guard='BDEHJ'.includes(id), invalidate='CDE'.includes(id);","""const fast='KLP'.includes(id), step=fast?5*M:Q;
 const sig=fast?shortFrames:normal;
 const guard=true, invalidate=false;""")
s=rep(s,"'ABCDEFGHIJ'.includes(id)","'BJKLP'.includes(id)")
s=rep(s,"const {ladder=false,risk=0}=config;","const {ladder=false,risk=0}=config;assert(risk===0);")
s=rep(s,'if(t%Q===0)','if(t%step===0)')
s=s.replace('t=bar+Q-M','t=bar+step-M')
s=rep(s,"const trigger=(d>0||id==='F')?m:bar>p.time?i.close:null;","const trigger=d>0?m:(i.qbar??bar)>p.time?(i.qclose??i.close):null;")
s=rep(s,'base&&bar>p.time&&d*i.trend<0','base&&(i.qbar??bar)>p.time&&d*i.trend<0')
s=rep(s,"if(ladder && n>=6) p.lock=Math.max(p.lock||0,n>=20?15:n>=10?7:4);","if(ladder&&n>=1.5*p.goal&&(p.lock||d*(m-p.take)>=0))p.lock=Math.max(p.lock||0,p.goal,.75*n);")
s=rep(s,"if(Math.abs(px/i.close-1)>.005)continue;","""if(kind==='continue'&&(d*(px-edge)<=0||d*(px-i.originPrice)>.50*i.anchorATR)){guards.add(s+i.bar);continue}
   if(Math.abs(px/i.close-1)>.005)continue;""")
s=rep(s,"target:p.lock||0,entry:p.entry","target:p.lock||0,entry:p.entry")
s=rep(s,"const i=offers.get(s),d=i.code[id],r=lots[s]","const i=offers.get(s),d=i.code[id],r=lots[s]")
s=rep(s,"const p={s,d,q,N,backs:0", "const p={s,d,q,N,backs:0")
s=rep(s,'hi:cn(hi),breach,firstDenied','hi:cn(hi),breach,firstDenied')
record(n,'engine.mjs',s)
print('PASS source',sha(Path(n).read_bytes()),'candidate',sha(s.encode()))
