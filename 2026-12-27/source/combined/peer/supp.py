from pathlib import Path
import difflib,sys,json
root=Path('peer')
def write(k,b):
 p=root/k
 if '--write' in sys.argv:p.write_bytes(b.encode())
 assert p.read_bytes()==b.encode()
def make(src,dst,b):
 a=(root/src).read_text('utf8')
 assert a!=b
 write(dst,b)
 write(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'peer/'+src,'peer/'+dst)))
z=json.loads((root/'out/carry.json').read_bytes())
days=sorted({i['signal'][:10] for i in z['trades'] if i['n'][0] in 'AB' and i['d']==1})
assert len(days)>1
write('days.json',json.dumps(days))
for n in ['Base','Double']:
 src='rule'+n+'.mjs'
 a=(root/src).read_text('utf8')
 a=a.replace('[699,15','[360,366,699,15')
 a=a.replace('  const a=inds[s],v=d.arm;',"""  const a=inds[s],v=d.arm;
  if(a.code.B===1&&d.skip!=null&&a.bar>=d.skip&&a.bar<d.skip+DAY)return false;""")
 assert 'd.skip' in a
 make(src,'test'+n+'.mjs',a)
a=(root/'sim.mjs').read_text('utf8')
b=a.replace("from './rule","from './test").replace("const label=['carry',","const label=['miss','y23','y24','carry',")
b=b.replace("if(label==='carry'){", """if(label==='miss'){intervals.push(['miss',dt('2025-01-01'),dt('2026-12-01')])}
else if(label==='y23'||label==='y24'){
 const folders=label==='y23'?['room/jan','flow/march','waves/holdMay','tap/holdNew','edgeLong/holdOct','momentum/hold23']:['janfeb','march24','april24','may24','june','july','august','fresh','outside','reserve'];
 const start=dt(label==='y23'?'2023-01-05':'2024-01-01'),stop=dt(label==='y23'?'2023-12-31':'2025-01-01');
 for(const s of pairs){
  const b=x[s];let prev=start;
  for(const folder of folders){
   const p=read(folder+'/'+s.slice(0,3)+'.json');
   assert(p.start+8*H===prev);
   for(let j=0;j<100;j++){
    const t=prev+(j-100)*H,r=[t,...p.warm[j]];
    if(b.hour.has(t))assert.deepEqual(r,b.hour.get(t));else b.hour.set(t,r);
   }
   for(let t=p.start;t<p.end;t+=M){
    const k=(t-p.start)/M;
    for(const [field,arr] of [['m',p.m],['tick',p.deals]]){
     const row=[t,...arr[k]];
     if(b[field].has(t))assert.deepEqual(row,b[field].get(t));else b[field].set(t,row);
    }
    if(t% (5*M)===4*M){
     const h=t-4*M,r=Array.from({length:5},(_,j)=>b.m.get(h+j*M));
     b.five.set(h,[h,r[0][1],Math.max(...r.map(i=>i[2])),Math.min(...r.map(i=>i[3])),r[4][4]]);
     b.v.set(h,[h,0,0,0,0,r.reduce((u,i)=>u+b.tick.get(i[0])[5],0)]);
    }
    if(t%H===59*M){
     const h=t-59*M,r=Array.from({length:60},(_,j)=>b.m.get(h+j*M));
     b.hour.set(h,[h,r[0][1],Math.max(...r.map(i=>i[2])),Math.min(...r.map(i=>i[3])),r[59][4]]);
    }
   }
   for(const [t,rate] of p.f)if(t>=start){
    if(!funds.has(t))funds.set(t,[]);
    const old=funds.get(t).find(r=>r.s===s);
    if(old){near(old.rate,rate);continue;}
    funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});b.f.push([t,rate]);
   }
   prev=p.end;
  }
  assert(prev===stop);
 }
 for(let j=start;j<=stop;j+=8*H)assert(funds.get(j).length===2);
 intervals.push([label,start,stop]);
}else if(label==='carry'){""")
b=b.replace("const runs=Array.from('AXYZPLNBTEJCWR')","const days=read('peer/days.json');const runs=label==='miss'?['A','B'].flatMap(v=>[...days,null].flatMap((d,j)=>['','2'].map(u=>v+'_'+j+'_'+u))):Array.from('AXYZPLNBTEJCWR')")
b=b.replace(" d.filter=(...args)"," if(label==='miss'){const day=days[+n.split('_')[1]];if(day)d.skip=dt(day);}\n d.filter=(...args)").replace(" tests.push({...ctx"," if(label!=='miss')tests.push({...ctx")
b=b.replace("e.finish(d,hi,label==='carry'?", "e.finish(d,hi,'miss y23 y24'.split(' ').includes(label)?'期末结算':label==='carry'?")
b=b[:b.index("if(label!=='next'){")]+"""if(label==='miss'){
 const old=read('peer/out/carry.json');
 for(const n of ['A','B','A2','B2']){
  const name=n[0]+'_'+days.length+'_'+n.slice(1);
  for(const item of ['accounts','trades']){
   const test=data[item].filter(r=>r.n===name).map(r=>({...r,n,g:'carry',id:'carry_2025-01-01_'+n}));
   assert.deepEqual(test,old[item].filter(r=>r.n===n));
  }
 }
}
"""+b[b.index('assert(!data.orders.length);const output='):]
b=b.replace("path='peer/out/'","path='peer/'")
make('sim.mjs','supp.mjs',b)
print('PASS supplementary',len(days))
