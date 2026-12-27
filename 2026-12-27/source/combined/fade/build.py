from data import *
(dest/'out').mkdir(exist_ok=True)
def engine(a):
 a=a.replace(" const n=++d.entries;", """ if(kind==='fast'&&s==='ETHUSDT'&&dir===-1&&d.mode2==='B'&&!i.released){
  ok(!d.watch);d.used[s]=i.bar;d.watch={i,t,edge,quote:px};return '观察五分钟'
 }
 const n=++d.entries;""",1)
 a=a.replace("if(lastClose>=p.edge&&px>=p.edge)exit(d,s,t,'收回前低');","""if(lastClose>=p.edge&&px>=p.edge)exit(d,s,t,'收回前低');
   else {
    const net=fillExit(p,quotes[s].trade).net;
    const f=d.five(p.signal,p.edge,t,px,'持仓',net);
    if(f.alert&&net<=0){
     if(d.mode2==='D')p.dueExit=t+M;
     else if('APTV'.includes(d.mode2))exit(d,s,t,'半程失效');
    }
   }""").replace("  else if(d.allGuard", """  else if(p.dueExit===t)exit(d,s,t,'延迟失效');
  else if(d.allGuard""")
 x=a.index("   const lead=d.closedPrice('BTCUSDT'")
 y=a.index('   d.logWatch(p,t,why);',x)
 a=a[:x]+"""   const f=d.five(p.i.bar,p.edge,t,now,'待开',null);
   const why=d.positions[s]||offers.has(s)?'冲突':!f.follow?'未守住':enter(d,s,t,{...p.i,released:true},rules[s]);
   f.result=why;
"""+a[y:]
 assert a.count('d.five(')==2 and a.count('d.mode2')==3
 return a
def run(a):
 a=a.replace('const runs=Array.from(\'BUVTHLQNPJXZ\').flatMap(n=>[n,n+\'2\']);',"""const observations=[];
const runs=['U','L'].flatMap(w=>['','A','T','V','P','D','B'].flatMap(y=>[w+y,w+y+'2']));
function five(ctx,id,n,y,t,edge,at,now,phase,net){
 assert(at===t+6*M&&Math.abs(x.ETHUSDT.m.get(at)[1]-now)<1e-7);
 const s=x.ETHUSDT,c=s.m.get(t-M)[4],half=(edge+c)/2;
 assert(edge>c);
 const levels=[],volumes=[];
 for(let j=0;j<5;j++){
  const u=t+j*M,r=s.m.get(u),v=s.tick.get(u);
  assert(r[0]===u&&v[0]===u&&u+M<=at-M&&v[5]>=0);
  levels.push(r[4]);volumes.push(v[5]);
 }
 const mask=levels.map(p=>p>=half),num=mask.filter(Boolean).length;
 const sum=a=>a.reduce((m,r)=>m+r,0);
 const all=sum(volumes),share=all?sum(volumes.filter((_,i)=>mask[i]))/all:null;
 const valid=volumes.every(v=>v>0);
 const price=levels[4]>=half&&now>=half;
 const alert=valid&&price&&(y==='P'||y==='T'&&num>=3||y==='V'&&share>=.5||!['V','T','P'].includes(y)&&num>=3&&share>=.5);
 const follow=valid&&levels[4]<half&&now<half&&num<3&&share<.5;
 const rec={...ctx,id,n,signal:cn(t),time:cn(at),phase,c,edge,half,num,share,last:levels[4],now,net,valid,price,alert,follow};
 observations.push(rec);return rec;
}""")
 a=a[:a.index(" const yes=({B:true")]+""" const yes=v==='U'||normal&&z.d96*dir>=0;
"""+a[a.index(" assert(typeof yes==="):]
 a=a.replace(" d.path=v==='B'?'B':'U';",""" d.mode2=n.slice(1).replace('2','')||'O';
 d.five=(...args)=>five(ctx,id,n,d.mode2,...args);
 d.path='U';""")
 a=a.replace("read('regime/warm.json')","read('fade/warm.json')").replace("['y22',begin,until]","['early22',begin,until]")
 a=a[:a.index("if(!['years','winter'].includes(label))")]+"""if(label!=='winter'){
 const old=read('regime/stress/'+label+'.json');
 for(const n of ['U','U2','L','L2']){
  for(const item of ['accounts','trades']){
   const x=data[item].filter(i=>i.n===n),y=old[item].filter(i=>i.n===n);
   assert.deepEqual(x,y);
   if(item==='accounts')data.matched+=x.length;else data.matchedTrades+=x.length;
  }
 }
}
assert(!data.orders.length);const output={observations,decisions,accounts:data.accounts,trades:data.trades};
"""+a[a.index('const raw=JSON.stringify(output)'):]
 a=a.replace("path='regime/out/'","path='fade/out/'")
 assert 'const observations=[]' in a and "d.mode2" in a
 return a
build('valid.mjs','7723A1A7C474F5FCAD09815FDC98FEC5AD8860D77614E4CCAC63131892B3CFF1',lambda a:dtchange(a).replace("winter?'regime'","winter?'fade'"))
build('shortBase.mjs','363B46B924F59661A8B2B198A1E4B7F231E95367B65B5A9AB4D358CFEAFAB0C7',engine)
build('shortDouble.mjs','2C54949BE2B8235381CC7A6474DF4C8F1453778A08938D74622D6E88EFBC367D',engine)
build('sim.mjs','4F5D5A22A5F097D8B7C3F9BDE3A8FA347B72DC7C28F547E9582F3D77B263621B',run)
print('PASS four sources and patches')
