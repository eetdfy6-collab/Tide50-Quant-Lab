from variant import prepare
for d in ['reference','A2']:
 prepare(d+'/variant.mjs',d+'/ordinary.mjs',[
  ('for(const [s,p] of Object.entries(d.locks)){\n  ok(!d.positions[s]&&p.left<t);','for(const [id,p] of Object.entries(d.locks)){\n  const s=p.s;ok(p.left<t);'),
  ('delete d.locks[s]','delete d.locks[id]'),
  ("d.variant==='V'","d.variant==='P'"),
  ('d.locks[s]={...p,left:t}', 'd.locks[p.n]={...p,left:t}'),
  ('Object.entries({...d.positions,...d.locks})','Object.entries(d.positions)'),
  ('if(offers.has(s)&&!d.positions[s])d.status[s]=enter(d,s,t,offers.get(s),rules[s]);',"""if(offers.has(s)&&!d.positions[s]){
   const offer=offers.get(s);
   if(offer.type.B==='breakout'&&Object.values(d.locks).some(p=>p.s===s&&p.d===offer.code.B))continue;
   d.status[s]=enter(d,s,t,offer,rules[s]);
  }""")])
prepare('reentry.mjs','ordinary.mjs',[
 ("'./reference/variant.mjs'","'./reference/ordinary.mjs'"),("'./A2/variant.mjs'","'./A2/ordinary.mjs'"),
 ("const runs=['V']","const runs=['P']"),
 ('for(const [s,p] of Object.entries(d.locks))d.historyLocks.push([s,p.since,p.left,hi]);','for(const p of Object.values(d.locks))d.historyLocks.push([p.s,p.since,p.left,hi]);'),
 ("  assert(op<left&&left<end&&!local.some(r=>r.s===s&&r.entry>=cn(left)&&r.entry<cn(end)));","""  const src=local.find(r=>r.s===s&&r.entry===cn(op));
  assert(src&&src.exit===cn(left)&&op<left&&left<end&&!local.some(r=>r.s===s&&r.type==='breakout'&&r.d===src.d&&r.entry>=cn(left)&&r.entry<cn(end)));"""),
 ("path='runs/v-'","path='runs/p-'")])
print('PASS prepared P')
