from pathlib import Path
import sys,difflib
def emit(f,dst,b):
 a=read(f)
 for n,s in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'tap/'+f,'waves/'+dst)))]:
  p=Path('waves',n)
  if '--generate' in sys.argv:p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
def read(f):return Path('tap',f).read_text('utf8')
b=read('input.mjs').replace('const holdNew=',"const holdMay=process.argv.includes('--holdMay'),holdNew=holdMay||").replace('begin=holdNew?', "begin=holdMay?Date.parse('2023-05-05T00:00:00+08:00'):holdNew?").replace('until=holdNew?', "until=holdMay?Date.parse('2023-07-04T00:00:00+08:00'):holdNew?").replace("path.resolve(holdNew?", "path.resolve(holdMay?'waves/holdMay':holdNew?")
emit('input.mjs','input.mjs',b)
for f in ('ageBase.mjs','ageDouble.mjs'):
 b=read(f).replace("!'DJRSFPVCABI'.includes(v)","v==='H'").replace("const defer=v==='T'&&a.crowded;","const defer=false;")
 b=b.replace("const priceOK=!p.tap?", "const priceOK=p.wave?px>=deep&&px<=p.edge+.25*p.atr:!p.tap?")
 emit(f,f,b)
a=read('age.mjs').replace("const label=['holdNew'","const label=['holdMay','holdNew'").replace("['D','F','A','B','I']","['D','H','I','E','T','S','F','A','B','Y','P']").replace("const data={events:","const data={trials:[],events:")
a=a.replace('function trial(g,lo,hi){',"""// Walk forward. A level belongs to one episode and cannot change on a later test.
const btc=x.BTCUSDT,trendCache=new Map();
function bullish(t){
 const end=Math.floor(t/H)*H;
 if(trendCache.has(end))return trendCache.get(end);
 const r=Array.from({length:100},(_,j)=>btc.hour.get(end-(100-j)*H)),h=r.slice(-24);
 assert(r.at(-1)[0]+H===end);
 const hi=Math.max(...h.map(v=>v[2])),lo=Math.min(...h.map(v=>v[3])),cl=h.at(-1)[4];
 const ema=[r[0][4]];
 for(const p of r.slice(1))ema.push(ema.at(-1)+2/21*(p[4]-ema.at(-1)));
 const up=cl>lo+.65*(hi-lo)&&cl>ema.at(-1)&&ema.at(-1)>ema.at(-4);
 trendCache.set(end,up);return up;
}
function step(w,at,ctx){
 const t=at-5*M,z=btc.five.get(t),close=z[4];
 assert(z[0]===t&&t% (5*M)===0);
 if(!w.p){
  if(!bullish(t))return;
  const edge=Math.max(...Array.from({length:60},(_,j)=>btc.five.get(t-(j+1)*5*M)[2]));
  if(z[1]>=edge||z[2]<edge)return;
  const u=Math.floor(t/Q)*Q,rows=bars(btc,u,Q,15);
  assert(rows.length===15&&rows.at(-1)[0]+Q===u);
  const atr=rows.slice(1).reduce((a,p,j)=>a+Math.max(p[2],rows[j][4])-Math.min(p[3],rows[j][4]),0)/14;
  const v=atr/rows.at(-1)[4];
  if(v<.0033||v>.015||close<edge-atr||close>edge+.25*atr)return;
  let formed=t-M;
  while(formed>=t-300*M&&btc.m.get(formed)[2]!==edge)formed-=M;
  assert(formed>=t-300*M);
  w.p={edge,atr,formed,first:at,last:at,min:close,armed:false,depths:[],count:1};
 }else{
  const p=w.p;
  if(at>p.first+3*H||close<p.edge-2*p.atr||close>p.edge+.5*p.atr){w.p=null;return}
  if(!p.armed||z[2]<p.edge-.1*p.atr){
   p.min=Math.min(p.min,close);if(close<=p.edge-.25*p.atr)p.armed=true;
   return;
  }
  p.depths.push((p.edge-p.min)/p.atr);
  p.last=at;p.min=close;p.armed=false;p.count++;
 }
 const {edge,atr,formed,first,depths,count}=w.p,age=(at-formed)/M,old=age>=120;
 const narrow=count>=3&&depths.at(-1)<depths.at(-2);
 const active=count>=2&&bullish(t)&&close>=edge-.25*atr&&close<=edge+.25*atr;
 const arms=!active?'':count===2?'E'+(old?'P':''):count===3?'T'+(narrow?'S':'F')+(old?'A':'')+(narrow?(old?'B':'Y'):''):'';
 data.trials.push({...ctx,at:cn(at),first:cn(first),formed:cn(formed),age,count,edge,atr,close,depth:depths.at(-1)??null,prior:depths.at(-2)??null,narrow,active,arms});
 if(arms)return {at,time:at,tap:true,wave:true,edge,atr,close,ratio:null,arms};
}
function trial(g,lo,hi){""")
a=a.replace(' let probe=null,tap=null',' let wave=null,w={},probe=null,tap=null').replace('  if(t%Q===5*M){','  if(t>lo&&t%(5*M)===0)wave=step(w,t,ctx);\n  if(t%Q===5*M){')
a=a[:a.index('   if(v===\'J\'&&')] + """   if(v==='I'&&tap&&t===tap.at+M&&!tap.shallow&&tap.age>=120)d.probe=tap;
   if(wave&&t===wave.at+M&&wave.arms.includes(v))d.probe=wave;
""" + a[a.index('   if(!maybe&&!d.probe'):]
a=a.replace("{\n for(const n of ['D','D2','F','F2']){\n  const old=read('tap/out/'+label+'.json');","""if(label!=='holdMay'){
 const ref1=read('tap/out/'+label+'.json'),ref2=read('tap/age/'+label+'.json');
 for(const n of ['D','D2','H','H2','I','I2']){
  const old=n[0]==='I'?ref2:ref1;""")
a=a.replace('const output={events:', 'const output={trials:data.trials,events:').replace("path='tap/age/'","path='waves/out/'")
emit('age.mjs','study.mjs',a)
