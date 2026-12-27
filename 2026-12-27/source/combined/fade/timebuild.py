from data import *
(dest/'time').mkdir(exist_ok=True)
def make(n,orig,fn):
 p=dest/orig;a=p.read_text('utf8');b=fn(a);assert b!=a
 q=dest/n;emit(q,b.encode());emit(dest/(n+'.patch'),''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),p.as_posix(),q.as_posix())).encode())
def engine(a):
 trigger="  else if(p.dueExit===t)exit(d,s,t,'延迟失效');"
 assert a.count(trigger)==1
 return a.replace(trigger,trigger+"""
  else if(s==='ETHUSDT'&&dir===-1&&p.kind==='fast'&&'HJKX'.includes(d.mode2)&&t===p.signal+({H:60,J:180,K:360,X:180}[d.mode2]+1)*M){
   const end=t-M,close=d.closedPrice(s,end),net=fillExit(p,quotes[s].trade).net;
   const fail=close>=p.entry&&px>=p.entry&&net<0;
   d.clocklog(p.signal,t,p.entry,close,px,net,fail);
   if(fail){
    if(d.mode2==='X')p.dueExit=t+M;
    else exit(d,s,t,'时间失效');
   }
  }""")
def sim(a):
 a=a.replace("from './short","from './time").replace("['','A','T','V','P','D','B']","['','H','J','K','X']").replace("const observations=[];","const observations=[],checks=[];")
 a=a.replace(" d.mode2=n.slice"," d.clocklog=(signal,t,entry,close,now,net,fail)=>checks.push({...ctx,id,n,signal:cn(signal),at:cn(t),entry,close,now,net,fail});\n d.mode2=n.slice")
 a=a.replace("if(label!=='winter'){\n const old=read('regime/stress/'","{\n const old=read('fade/out/'")
 a=a.replace("const output={observations,decisions,accounts:","const output={checks,accounts:").replace("path='fade/out/'","path='fade/time/'")
 assert "path='fade/time/'" in a and "const old=read('fade/out/'" in a and "import * as standard from './timeBase.mjs'" in a
 return a
for name in ['Base.mjs','Double.mjs']:make('time'+name,'short'+name,engine)
make('time.mjs','sim.mjs',sim)
print('PASS time engine and patches')
