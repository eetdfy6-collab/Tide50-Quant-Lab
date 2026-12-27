from pathlib import Path
import difflib,hashlib
root=Path('edgeLong')
def gen(file,ops):
 a=b=Path('momentum',file).read_text('utf8')
 for key,val in ops:
  assert b.count(key)==1,key
  b=b.replace(key,val)
 for p,data in [(file,b),(file+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'momentum/'+file,'edgeLong/'+file)))]:
  f=root/p
  if '--generate' in __import__('sys').argv:f.write_bytes(data.encode())
  assert f.read_bytes()==data.encode()
 print(file,hashlib.sha256(a.encode()).hexdigest()[:12],hashlib.sha256(b.encode()).hexdigest()[:12])
gen('input.mjs',[
 ("const hold23=", "const holdOct=process.argv.includes('--holdOct'),hold23=holdOct||"),
 ("begin=hold23?","begin=holdOct?Date.parse('2023-09-02T00:00:00+08:00'):hold23?"),
 ("until=hold23?","until=holdOct?Date.parse('2023-11-01T00:00:00+08:00'):hold23?"),
 ("path.resolve(hold23?","path.resolve(holdOct?'edgeLong/holdOct':hold23?")])
for f in ('reference.mjs','A2.mjs'):
 a=Path('momentum',f).read_text('utf8')
 gen(f,[
 ("const trigger=(dir>0)?px", "const trigger=(dir>0&&!(s==='BTCUSDT'&&d.arm==='L'))?px"),
 ("const list=ready","let list=ready"),
 (" let offers=new Map();",""" list=list.filter(s=>{
  const a=inds[s],v=d.arm;
  if(s!=='BTCUSDT'||a.code.B!==1)return true;
  if(v==='N')return false;
  if(!['breakout','fast'].includes(a.type.B))return true;
  return !'DEVBW'.includes(v)&&(v!=='G'||a.v>=3);
 });
 let offers=new Map();"""),
 (next(i for i in a.splitlines() if 'const blocked=' in i),"     const blocked=a.crowded;"),
 ("  const test=d.test[s];","""  if(s==='BTCUSDT'&&d.probe){
   const p=d.probe;delete d.probe;
   const px=quotes[s].price,dir=p.pre?'pre':'probe';
   ok(t===p.time+M&&p.time>d.start);
   if(!d.positions[s]&&!offers.has(s)&&!queue.has(s)&&!d.deferred[s]&&
      (p.pre?px<=p.edge&&px>=p.edge-.25*p.atr:px>p.edge)&&px-p.close<=.5*p.atr){
    const obj={bar:p.time,close:p.close,reference:p.close,atr:p.atr,er:null,v:p.ratio,code:{B:1},edges:{B:p.edge},type:{B:dir},start:{B:p.at}};
    d.status[s]=enter(d,s,t,obj,rules[s]);
   }
  }
  const test=d.test[s];""")
 ])
gen('study.mjs',[
 ("const label=['hold23'","const label=['holdOct','hold23'"),
 ("['O','H','M','P','C','T','S']","['H','N','D','G','L','E','V','W','B']"),
 ("const data={diag:","const data={probes:[],directs:[],diag:"),
 (" for(const s of pairs) {\n  const i=orig", """ for(const s of pairs) {
  const i=orig"""),
 ("   i.high=Math.max", "   if(s==='BTCUSDT'&&d===1)data.directs.push({...ctx,signal:cn(t),ratio:i.v,edge:i.edges.B,close:i.close,atr:i.atr,er:i.er});\n   i.high=Math.max"),
 ("function trial(g,lo,hi){","""// Called only when the first 5m candle has fully closed. No future-bar filter.
function inspect(at,ctx){
 const t=at-5*M,a=x.BTCUSDT,hour=Math.floor(t/H)*H;
 const hr=Array.from({length:100},(_,j)=>a.hour.get(hour-(100-j)*H));
 const h=hr.slice(-24),hi=Math.max(...h.map(p=>p[2])),lo=Math.min(...h.map(p=>p[3])),cl=hr.at(-1)[4];
 if(cl<=lo+.65*(hi-lo))return;
 const ema=[hr[0][4]];
 for(const p of hr.slice(1))ema.push(ema.at(-1)+2/21*(p[4]-ema.at(-1)));
 if(cl<=ema.at(-1)||ema.at(-1)<=ema.at(-4))return;
 const r=bars(a,t,Q,20);
 assert(r.length===20&&r.at(-1)[0]+Q===t&&hr.at(-1)[0]+H<=t);
 const atr=r.slice(-14).reduce((u,p,j)=>u+Math.max(p[2],r[j+5][4])-Math.min(p[3],r[j+5][4]),0)/14;
 const edge=Math.max(...r.map(p=>p[2])),z=a.five.get(t),close=z[4],range=z[2]-z[3],pre=close<=edge;
 assert(z[0]+5*M===at);
 if(atr/close<.0033||atr/close>.015||range<=0||range>3*atr||z[2]-close>.25*range||close<edge-.25*atr||close>edge+atr)return;
 const risk=Math.min(.02,Math.max(.008,2*atr/close));
 if(hi>close&&hi/close-1<2*risk)return;
 const volumes=r.map(p=>[0,5,10].reduce((n,k)=>n+a.v.get(p[0]+k*M)[5],0)).sort((a,b)=>a-b);
 const med=(volumes[9]+volumes[10])/2,ratio=3*a.v.get(t)[5]/med;
 assert(med>0&&Number.isFinite(ratio));
 if(ratio<1.5)return;
 data.probes.push({...ctx,time:cn(at),pre,edge,atr,close,ratio,touch:z[2]>=edge});
 return {at,time:at,edge,atr,close,ratio,pre};
}
function trial(g,lo,hi){"""),
 (" let plan,waiting=", " let probe=null,pending=null,plan,waiting="),
 ("  const maybe=plan.signal","""  if(t%Q===5*M){
   probe=inspect(t,ctx);
   pending=probe&&!probe.pre?probe:null;
  }
  const first=t%Q===6*M&&probe;
  let later=null;
  if(t%Q===M&&pending){
   const close=closed('BTCUSDT',t-M);
   if(close>pending.edge)later={...pending,time:t-M,close};
   pending=null;
  }
  const maybe=plan.signal"""),
 ("   if(!maybe&&!Object.keys(d.test)", """   if(first&&((probe.pre&&v==='B')||(!probe.pre&&(v==='E'||(v==='V'&&probe.ratio>=3)))))d.probe=probe;
   if(later&&v==='W')d.probe=later;
   if(!maybe&&!d.probe&&!Object.keys(d.test)"""),
 ("if(label!=='hold23')","if(label!=='holdOct')"),
 ("const old=read('followup/out/","const old=read('momentum/out/"),
 ("['O','O2','H','H2']","['H','H2']"),
 ("const output={diag:","const output={probes:data.probes,directs:data.directs,diag:"),
 ("path='momentum/out/'","path='edgeLong/out/'")])
