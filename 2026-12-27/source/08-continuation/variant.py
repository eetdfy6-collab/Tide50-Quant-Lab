from build import prepare
ghost="""
 // A separate virtual position consumes no equity. No exit time is looked up.
 d.locks??={};
 for(const [s,p] of Object.entries(d.locks)){
  ok(!d.positions[s]&&p.left<t);
  for(const a of rates)if(a.s===s&&a.t===t)p.fund-=p.q*a.rate*a.price;
  const i=inds[s],dir=p.d,px=quotes[s].price,last=candles[s];
  const pierce=last&&last[0]>=Math.max(p.since,p.changed||0)&&dir*(last[dir>0?3:2]-p.stop)<=0;
  const trigger=dir>0?px:i.bar>p.since?i.close:null;
  if(!pierce&&!p.protected&&trigger!=null&&dir*(trigger/p.entry-1)>=p.dist){
   p.stop=rounded(p.entry*(1+dir*.0025),p.tick,dir>0);p.protected=true;p.changed=t;
  }
  if(pierce||dir*(px-p.stop)<=0||dir*(px-p.take)>=0&&quotes[s].trade&&fillExit(p,quotes[s].trade).net>=p.goal||
    i.bar>p.since&&dir*i.trend<0||t-p.since>=12*H){
   d.historyLocks.push([s,p.since,p.left,t]);delete d.locks[s];
  }
 }
"""
for f in ['reference','A2']:
 prepare(f+'/engineR.mjs',f+'/variant.mjs',[
 (' const minute=Math.floor(t/M)*M;',ghost+' const minute=Math.floor(t/M)*M;'),
 ("['X','S','D'].includes(d.variant)","d.variant==='V'"),
 ("if(p.firstR&&t>p.firstR&&(d.variant==='X'||p.weak))","if(p.firstR&&t>p.firstR)"),
 ("     exit(d,s,t,'提前止盈');","     d.locks[s]={...p,left:t};exit(d,s,t,'提前止盈');"),
 ("held=new Map(Object.entries(d.positions))","held=new Map(Object.entries({...d.positions,...d.locks}))")
 ])
prepare('replay.mjs','reentry.mjs',[
 ("'./reference/engineR.mjs'","'./reference/variant.mjs'"),("'./A2/engineR.mjs'","'./A2/variant.mjs'"),
 ("const compare=label!=='june24';","const compare=false;"),
 ("['A','S','X','D','J','B','K']","['V']"),
 ("d.variant=v;","d.variant=v;d.historyLocks=[];d.locks={};"),
 ("if(!maybe&&!Object.keys(d.positions).length","if(!maybe&&!Object.keys(d.locks).length&&!Object.keys(d.positions).length"),
 ("data.trades.push(...local);","""data.trades.push(...local);
 for(const [s,p] of Object.entries(d.locks))d.historyLocks.push([s,p.since,p.left,hi]);
 assert(d.historyLocks.length===local.filter(r=>r.why==='提前止盈').length);
 for(const [s,op,left,end] of d.historyLocks){
  assert(op<left&&left<end&&!local.some(r=>r.s===s&&r.entry>=cn(left)&&r.entry<cn(end)));
  (data.history??=[]).push({...meta,s,entry:cn(op),took:cn(left),released:cn(end)});
 }"""),
 ("path='runs/'+label","path='runs/v-'+label")])
print('PASS prepared V')
