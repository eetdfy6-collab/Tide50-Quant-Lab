from prepare import copy,sys,d,Path
src='waves/study.mjs';a=Path(src).read_text('utf8')
s=a.replace("'./age","'../waves/age").replace("const label=['holdMay'", "const label=['early','holdMay'")
s=s[:s.index(' const runs=')]+"""const micro=process.argv.includes('--micro'),tape=micro?read('flow/book.json'):{};
const runs=Array.from(micro?'DEOFABTK':'DHEJGCVW').flatMap(n=>[n,n+'2']);
"""+s[s.index('const band='):]
p=s.index(' const arms=!active?')
s=s[:p]+""" if(!active||count!==2)return;
 const past=Array.from({length:20},(_,j)=>btc.v.get(t-(j+1)*5*M)[5]).sort((a,b)=>a-b);
 const med=(past[9]+past[10])/2,vol=btc.v.get(t)[5];
 const R=vol/med,P=(close-btc.m.get(t-M)[4])/atr;
 assert(med>0&&vol>0);
 let arms='E'+(R>=1?'J':'')+(P>=.25?'G':'')+(R>=1&&P>=.25?'C':'')+(R>=1?(P/R>=.25?'V':'W'):'');
 let buy=null;
 if(micro){
   const b=tape[at];arms='E';
   if(b){
    near(vol,b.buy+b.sell);buy=b.buy/vol;
    const weak=b.buy>b.sell&&P<.25,catching=b.buy<b.sell&&P>=0;
    arms+='O'+(weak?'A':'F')+(catching?'B':'')+(b.buy>b.sell&&P>=.25?'T':'')+(b.buy>=b.sell&&P>=0?'K':'');
   }
 }
 data.trials.push({...ctx,at:cn(at),first:cn(first),formed:cn(formed),age,count,edge,atr,close,vol,med,R,P,eff:P/R,buy,arms});
"""+s[s.index(' if(arms)return {at,time:at,tap:true,wave:true,edge,atr,close,ratio:null,arms};'):]
s=s[:s.index("if(label!=='holdMay'){")]+"""if(label!=='early'){
 const old=read('waves/out/'+label+'.json');
 for(const n of runs.filter(n=>'DHE'.includes(n[0]))){
  const test=r=>r.n===n;
  for(const item of ['accounts','trades','attempts'])assert.deepEqual(data[item].filter(test),old[item].filter(test));
  data.matched+=old.accounts.filter(test).length;data.matchedTrades+=old.trades.filter(test).length;
 }
 assert.deepEqual(data.trials.map(r=>r.at),old.trials.filter(r=>r.arms.includes('E')).map(r=>r.at));
}
"""+s[s.index('assert(!data.orders.length);const output='):]
s=s.replace("path='waves/out/'+label+'.json'","path=micro?'flow/micro.json':'flow/out/'+label+'.json'")
copy(src,'sim.mjs',a,s)
print('PASS generated')
