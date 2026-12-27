from pathlib import Path
import sys,difflib
def emit(src,dst,b):
 a=Path('edgeLong',src).read_text('utf8')
 for n,t in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'edgeLong/'+src,'tap/'+dst)))]:
  f=Path('tap',n)
  if '--generate' in sys.argv:f.write_bytes(t.encode())
  assert f.read_bytes()==t.encode()
def read(f):return Path('edgeLong',f).read_text('utf8')
a=read('input.mjs').replace('const holdOct=',"const holdNew=process.argv.includes('--holdNew'),holdOct=holdNew||").replace('begin=holdOct?', "begin=holdNew?Date.parse('2023-07-04T00:00:00+08:00'):holdOct?").replace('until=holdOct?', "until=holdNew?Date.parse('2023-09-02T00:00:00+08:00'):holdOct?").replace("path.resolve(holdOct?", "path.resolve(holdNew?'tap/holdNew':holdOct?")
emit('input.mjs','input.mjs',a)
for f in ('extraBase.mjs','extraDouble.mjs'):
 a=read(f).replace("!'DEVBWJU'.includes(v)", "!'DJRSFPVC'.includes(v)")
 a=a.replace("dir=p.pre?'pre':'probe';","dir=p.tap?'tap':'pre';")
 a=a.replace("   if(!d.positions[s]&&!offers.has(s)&&!queue.has(s)&&!d.deferred[s]&&\n      (p.pre?px<=p.edge&&px>=p.edge-.25*p.atr:px>p.edge)&&px-p.close<=.5*p.atr){","""   const deep=p.edge-.25*p.atr,wide=p.edge-p.atr;
   const priceOK=!p.tap?px<=p.edge&&px>=deep:p.late?
     (px>p.initial&&px<=p.edge+.5*p.atr&&(d.arm!=='C'||px>p.edge)):
     px<=p.edge&&px>=wide&&(p.shallow?px>=deep:px<deep);
   const busy=!!(d.positions[s]||offers.has(s)||queue.has(s)||d.deferred[s]);
   const log={at:p.at,t,px,priceOK,busy,outcome:busy?'busy':'price'};
   if(p.tap)d.attempts.push(log);
   if(!busy&&priceOK&&px-p.close<=.5*p.atr){""")
 a=a.replace("    d.status[s]=enter(d,s,t,obj,rules[s]);","    d.status[s]=log.outcome=enter(d,s,t,obj,rules[s]);")
 emit(f,f,a)
a=read('extra.mjs').replace("const label=['holdOct'","const label=['holdNew','holdOct'").replace("['H','B','J','U','X','Y']","['H','D','J','R','S','F','P','V','C']").replace("const data={probes:","const data={events:[],attempts:[],probes:").replace("arm:v,test:","arm:v,attempts:[],test:")
a=a.replace("function inspect(at,ctx){","function inspect(at,ctx,register){")
a=a.replace(" if(atr/close<.0033", """ const prev=r.at(-1)[4];
 if(prev<edge&&z[1]<edge&&z[2]>=edge&&close<=edge&&close>=edge-atr&&atr/prev>=.0033&&atr/prev<=.015)
  register({tap:true,at,time:at,close,initial:close,edge,atr,shallow:close>=edge-.25*atr,vol:a.v.get(t)[5],ratio:null});
 if(atr/close<.0033""")
a=a.replace(' let probe=null,pending=null,plan,waiting={};',' let probe=null,tap=null,priorTap=-Infinity,plan,waiting={};')
a=a[:a.index("   probe=inspect")] + """   tap=null;
   probe=inspect(t,ctx,p=>{
    if(t-priorTap>=H){
     priorTap=t;tap=p;data.events.push({...ctx,time:cn(t),close:p.close,edge:p.edge,atr:p.atr,shallow:p.shallow,vol:p.vol});
    }
   });
  }
  let later=null;
  if(tap&&t===tap.at+6*M&&tap.shallow){
    const cl=closed('BTCUSDT',t-M),vol=x.BTCUSDT.v.get(tap.at)[5];
    if(cl>tap.close)later={...tap,late:true,time:t-M,close:cl,dry:vol<tap.vol};
  }
""" + a[a.index('  const maybe=plan.signal'):]
a=a[:a.index('   if(first&&')] + """   if(v==='J'&&t%Q===6*M&&probe?.pre&&[1,2,3,4,5,6].some(j=>x.BTCUSDT.m.get(t-j*M)[2]>=probe.edge))d.probe=probe;
   if(tap&&t===tap.at+M&&(v==='R'||v===(tap.shallow?'S':'F')))d.probe=tap;
   if(later&&(v==='P'||(v==='V'&&later.dry)||(v==='C'&&later.close>later.edge)))d.probe=later;
""" + a[a.index('   if(!maybe&&!d.probe'):]
a=a.replace(" data.trades.push(...local);"," data.trades.push(...local);\n for(const p of d.attempts)data.attempts.push({...meta,...p,at:cn(p.at),t:cn(p.t)});")
a=a.replace("{\n const old=read('edgeLong/out/'+label+'.json');\n for(const n of ['H','H2','B','B2']){","""if(label!=='holdNew'){
 for(const n of ['H','H2','D','D2','J','J2']){
  const old=read('edgeLong/'+(n[0]==='J'?'extra':'out')+'/'+label+'.json');""")
a=a.replace('const output={probes:', 'const output={events:data.events,attempts:data.attempts,probes:').replace("path='edgeLong/extra/'","path='tap/out/'")
a=a.replace("includes(extra.origin)&&v!=='R'","includes(extra.origin)") # R now adds all rejections; old disabled retest experiment is not used.
emit('extra.mjs','study.mjs',a)
