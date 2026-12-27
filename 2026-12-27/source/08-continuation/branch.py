from build import prepare
prepare('reference/market.mjs','reference/origin.mjs',[
 ("put(w.dir,'retest',w.edge,w.time);","f.origin=w.origin;put(w.dir,'retest',w.edge,w.time);"),
 ('{edge,dir:d,time:t,atr:f.atr}', '{edge,dir:d,time:t,atr:f.atr,origin:kind}')])
prepare('replay.mjs','branch.mjs',[
 ("'./reference/market.mjs'","'./reference/origin.mjs'"),
 ("const compare=label!=='june24';","const compare=false;"),
 ("['A','S','X','D','J','B','K']","['A','F','C','R']"),
 ("if(v!=='B'&&v!=='K')return orig;","""if(v==='A')return orig;
 if(['F','C','R'].includes(v))return map(s=>{
  const i=orig[s];
  if(i.type.B!=='retest')return i;
  assert(['fast','breakout'].includes(i.origin));
  return v==='R'||(v==='F')===(i.origin==='fast')?{...i,code:{}}:i;
 });"""),
 ("  local.push({...meta,...extra,k,s:o.s,", """  if(o.reason==='retest'){
   extra.origin=table.get(o.signal)[o.s].origin;
   assert(['fast','breakout'].includes(extra.origin)&&v!=='R'&&(v!=='F'||extra.origin==='breakout')&&(v!=='C'||extra.origin==='fast'));
  }
  local.push({...meta,...extra,k,s:o.s,"""),
 ("const raw=JSON.stringify(data),path='runs/'+label", """const old=read('runs/'+label+'.json');
assert.deepEqual(data.accounts.filter(i=>i.n.startsWith('A')),old.accounts.filter(i=>i.n.startsWith('A')));
assert.deepEqual(data.trades.filter(i=>i.n.startsWith('A')).map(({origin,...rest})=>rest),old.trades.filter(i=>i.n.startsWith('A')));
const raw=JSON.stringify({accounts:data.accounts,trades:data.trades}),path='runs/branch-'+label""")])
print('PASS prepared branch')
