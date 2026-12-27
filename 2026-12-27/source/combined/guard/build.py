from source import *
for name in ('ageBase.mjs','ageDouble.mjs'):
 f='waves/'+name
 a=Path(f).read_text('utf8')
 b=a.replace('[10,15,28,29,30,31]','[10,15,25,28,29,30,31]').replace("const stop=rounded(entry*(1-dir*dist),r.tick,dir>0),take=","let stop=rounded(entry*(1-dir*dist),r.tick,dir>0);const take=")
 pos=b.index(' const margin=N/LEVERAGE')
 b=b[:pos]+""" if(kind==='tap'&&'SCKB'.includes(d.method)){
   const structural=Number(((Math.floor(d.floorPrice/r.tick+1e-7)-1)*r.tick).toFixed(8));
   const anchored=rounded(i.close*(1-dist),r.tick,true);
   stop=d.method==='K'?anchored:d.method==='C'?Math.max(stop,structural):structural;
   if(stop>=Math.min(px,entry))return 'invalid';
   if(stop<entry*.98-1e-7)return 'wide';
 }
"""+b[pos:]
 key="  else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');"
 b=b.replace(key,key+"""
  else if(d.allGuard||p.kind==='tap'&&'PGB'.includes(d.method)){
   const net=fillExit(p,quotes[s].trade).net;
   p.best=Math.max(p.best??-Infinity,net);
   const qualify=net>=p.goal&&(d.method==='P'||p.best-net>=.25*p.goal);
   if(qualify&&p.ready===t-M)exit(d,s,t,'提前止盈');
   else p.ready=qualify?t:null;
  }""")
 assert b!=a and 'p.best' in b and 'let stop=rounded' in b
 copy(f,name,b)
src='flow/sim.mjs';a=Path(src).read_text('utf8')
b=a.replace('../waves/age','./age').replace("const label=['early'","const label=['winter','recent','jan','early'")
b=b.replace("if(label==='month'){","if(label==='recent'){assert(until>=dt('2026-12-26'));intervals.push(['recent',dt('2026-12-01'),dt('2026-12-26')]);}else if(label==='month'){",1)
b=b.replace("e.finish(d,hi,meta.g==='last'?", "e.finish(d,hi,label==='recent'?'25 天到期':meta.g==='last'?")
b=b.replace("micro?'DEOFABTK':'DHEJGCVW'","'DEVSKCPGBskcpgbUZ'").replace("variant:'O',arm:v,","variant:'O',arm:'D',method:v.toUpperCase(),allGuard:v==='U'||v==='Z',")
b=b.replace("if(arms)return {at,time:at,tap:true,wave:true,edge,atr,close,ratio:null,arms};","""const lows=Array.from({length:(at-first)/M},(_,j)=>btc.m.get(first+j*M)[3]);
 assert(lows.length>=10&&lows.length<=180);
 if(arms)return {at,time:at,tap:true,wave:true,edge,atr,close,ratio:null,arms,floorPrice:Math.min(...lows)};""")
b=b.replace("if(wave&&t===wave.at+M&&wave.arms.includes(v))d.probe=wave;","""if(wave&&t===wave.at+M&&v!=='D'&&v!=='Z'&&((v!=='V'&&v!=='U'&&v===v.toUpperCase())||wave.arms.includes('V'))){
    d.floorPrice=wave.floorPrice;d.probe=wave;
   }""")
b=b[:b.index("if(label!=='early'){")]+"""if(label!=='winter'){
 const old=read('room/out/'+label+'.json');
 for(const n of runs.filter(n=>'DEV'.includes(n[0]))){
  const test=r=>r.n===n;
  for(const item of ['accounts','trades'])assert.deepEqual(data[item].filter(test),old[item].filter(test));
  data.matched+=old.accounts.filter(test).length;data.matchedTrades+=old.trades.filter(test).length;
 }
 assert.deepEqual(data.trials,old.trials);
}
assert(!data.orders.length);const output={trials:data.trials,attempts:data.attempts,accounts:data.accounts,trades:data.trades,matched:data.matched,matchedTrades:data.matchedTrades};
const raw=JSON.stringify(output),path='guard/out/'+label+'.json';
"""+b[b.index('if(!fs.existsSync(path)'):]
copy(src,'sim.mjs',b)
print('PASS generated')
