from source import *
for n in ('ageBase.mjs','ageDouble.mjs'):
 src='waves/'+n
 a=Path(src).read_text('utf8')
 key=' const n=++d.entries;'
 b=a.replace(key,""" if(kind==='tap'&&d.judge){
  const veto=d.judge(d,{t,q,entry,margin,goal,take,eq,F,SL,tick:r.tick,step:r.step});
  if(veto)return veto;
 }
"""+key,1)
 assert b!=a
 copy(src,n,b)
src='flow/sim.mjs'
a=Path(src).read_text('utf8')
b=a.replace("../waves/age","./age").replace("['early','holdMay'","['jan','early','holdMay'").replace("micro?'DEOFABTK':'DHEJGCVW'","'DEVABCFLMQabcf lmq'.replace(' ','')").replace("variant:'O',arm:v,", "variant:'O',arm:'D',")
b=b.replace(" if(v==='I'&&tap&&t===tap.at+M&&!tap.shallow&&tap.age>=120)d.probe=tap;","")
b=b[:b.index("   if(wave&&t===wave.at+M")]+"""   const mode=v.toUpperCase(),isV=v==='V'||v!==mode;
   let proposed=null;
   if(d.again&&d.again.at+6*M===t){
     const prev=d.again;d.again=null;
     assert(!(wave&&t===wave.at+M));
     const log=d.attempts.find(a=>a.at===prev.at);
     const cl=closed('BTCUSDT',t-M),m=btc.m.get(t)[1];
     const trend=bullish(t-M),recover=cl>prev.edge&&cl<=prev.edge+.25*prev.atr&&m>prev.edge&&trend;
     const busy=d.ledger.some(a=>a.s==='BTCUSDT'&&a.net===null&&a.t>prev.at&&a.t<t);
     Object.assign(log,{cl,lateMark:m,trend,recover,intervening:busy});
     if(!busy&&(mode==='B'||recover))proposed={...prev,time:t-M};
   }
   if(wave&&t===wave.at+M&&v!=='D'&&(!isV||wave.arms.includes('V')))proposed=wave;
   if(proposed){
    d.probe=proposed;
    d.judge=(a,r)=>{
      const log=a.attempts.at(-1),p=proposed;
      assert(p.at===log.at&&t===log.t&&r.t===t);
      const drop=p.close>p.edge&&log.px<=p.edge;
      const info=room(p,r,log.px);
      Object.assign(log,{drop,...info});
      if(p.time!==p.at)return '';
      if(drop&&'AQ'.includes(mode))return 'cancel';
      if(drop&&'BC'.includes(mode)){
       assert(!a.again);
       if(t+5*M>=hi)return 'expired';
       a.again=p;return 'wait'
      }
      if(mode==='F'&&!info.passNet)return 'net';
      if('LQ'.includes(mode)&&!info.passFull)return 'full';
      if(mode==='M'&&!info.passRange)return 'range';
      return '';
    };
   }
"""+b[b.index("   if(!maybe&&!d.probe"):]
judge="""function room(p,r,m){
 const end=Math.floor((p.at-5*M)/H)*H;
 const bars=Array.from({length:96},(_,j)=>btc.hour.get(end-(96-j)*H));
 assert(bars.every(Boolean)&&bars.at(-1)[0]+H===end);
 const h24=Math.max(...bars.slice(-24).map(i=>i[2]));
 const inc=Array.from({length:8},(_,k)=>{const z=bars.slice(k*12,k*12+12);return Math.max(...z.map(i=>i[2]))/z[0][1]-1}).sort((a,b)=>a-b);
 const budget=m*(1+(inc[3]+inc[4])/2);
 const minExit=(r.entry*(1+r.F)+r.goal/r.q)/((1-r.SL)*(1-r.F));
 const full=Math.max(minExit,r.take),known=h24>Math.max(p.edge,m);
 return {...r,t:r.t,h24,budget,minExit,full,known,passNet:!known||h24>=minExit,passFull:!known||h24>=full,passRange:budget>=full};
}
"""
b=b.replace("function trial(g,lo,hi){",judge+"function trial(g,lo,hi){")
b=b[:b.index("if(label!=='early'){")]+"""if(label!=='jan'){
 const old=read('flow/out/'+label+'.json');
 for(const n of runs.filter(n=>'DEV'.includes(n[0]))){
  const test=r=>r.n===n;
  for(const item of ['accounts','trades'])assert.deepEqual(data[item].filter(test),old[item].filter(test));
  const att=old.attempts.filter(test);
  assert.deepEqual(data.attempts.filter(test).map((i,k)=>Object.fromEntries(Object.keys(att[k]).map(x=>[x,i[x]]))),att);
  data.matched+=old.accounts.filter(test).length;data.matchedTrades+=old.trades.filter(test).length;
 }
 assert.deepEqual(data.trials,old.trials);
}
assert(!data.orders.length);const output={trials:data.trials,attempts:data.attempts,accounts:data.accounts,trades:data.trades,matched:data.matched,matchedTrades:data.matchedTrades};
const raw=JSON.stringify(output),path='room/out/'+label+'.json';
"""+b[b.index('if(!fs.existsSync(path)'):]
copy(src,'sim.mjs',b)
print('PASS generated')
