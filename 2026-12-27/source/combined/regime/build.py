from pathlib import Path
import sys,difflib,hashlib
root=Path('regime')
(root/'out').mkdir(exist_ok=True)
def build(n,src,fn,h):
 p=Path(src);a=p.read_text('utf8')
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
 b=fn(a);assert a!=b
 for dest,d in [(n,b),(n+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),src,'regime/'+n)))]:
  f=root/dest
  if '--write' in sys.argv and not f.exists():f.write_bytes(d.encode())
  assert f.read_bytes()==d.encode(),dest
def engine(s):
 k=' const n=++d.entries;\n d.positions[s]={n,s,q,d:dir,';assert s.count(k)==1
 s=s.replace(k,""" if(!d.pass(s,i.bar,t,dir,kind)){d.used[s]=i.bar;return '环境过滤';}
"""+k)
 return s.replace('[360,366,699,15,25,28,29,30,31,22/24].includes(d.span/DAY)','(Number.isInteger(d.span/DAY)&&d.span>=DAY&&d.span<=699*DAY||d.span===22*H)')
build('shortBase.mjs','reclaim/shortBase.mjs',engine,'d77dc0a5d234f37d7f1799928e9e6ba2fbc8ae328aeeb510b423df37d3ab823e')
build('shortDouble.mjs','reclaim/shortDouble.mjs',engine,'111584c2991493fe8a99990df4effa03d8bf7052318bd79f1d59bebc33b8634d')
def valid(a):
 return a.replace("winter?'guard/nov'","winter?'regime'").replace('2022-10-07T','2022-08-08T').replace('2022-12-06T','2022-10-07T')
build('valid.mjs','guard/valid.mjs',valid,'5bd3a99868d47d1829190083b5f1f499540231e36f07f8a3cd8fc24c6ee26fb9')
def sim(a):
 s=a.replace("from '../guard/valid.mjs'","from './valid.mjs'").replace("const label=['miss'","const label=['years','miss'")
 s=s.replace("}else if(label==='carry'){",""" const year=label==='y23'?2023:2024;
 intervals.push(['align'+year,dt(year+'-01-05'),dt(year+'-12-01')]);
 for(let j=0;j<12;j++){
  const u=i=>Date.UTC(year,i,1)-8*H;
  if(u(j)>=start&&u(j+1)<=stop)intervals.push(['month',u(j),u(j+1)]);
 }
}else if(label==='years'){
 intervals.push(['y25',dt('2025-01-01'),dt('2026-01-01')],['y26',dt('2026-01-01'),dt('2026-12-01')]);
 for(const year of [2025,2026])intervals.push(['align'+year,dt(year+'-01-05'),dt(year+'-12-01')]);
}else if(label==='carry'){""")
 s=s.replace(" for(const [lo,hi] of read('guard/nov/warm.json').dates){",""" intervals.push(['y22',begin,until]);
 for(const [lo,hi] of read('regime/warm.json').dates){""")
 s=s[:s.index('const days=')]+"""const runs=Array.from('BUVTHLQNPJXZ').flatMap(n=>[n,n+'2']);
const memo=new Map(),decisions=[];
function environment(s,t){
 const h=Math.floor(t/H)*H,k=key(s,h);
 if(memo.has(k))return memo.get(k);
 const hist=coin=>Array.from({length:97},(_,j)=>{
  const r=x[coin].hour.get(h-(97-j)*H);
  assert(r&&r[0]===h-(97-j)*H&&r[0]+H<=t);return r;
 });
 const b=hist('BTCUSDT'),e=hist('ETHUSDT'),r=s==='BTCUSDT'?b:e;
 const side=(a,z)=>Math.sign(a.at(-1)[4]-a.at(-1-z)[4]);
 const both=z=>side(b,z)===side(e,z)?side(b,z):0;
 const dist=r.slice(-24).reduce((n,p,j)=>n+Math.abs(p[4]-r[j+72][4]),0);
 const eff=dist?Math.abs(r[96][4]-r[72][4])/dist:0;
 const amp=Array.from({length:4},(_,j)=>{
  const c=r.slice(1+j*24,25+j*24);return (Math.max(...c.map(p=>p[2]))-Math.min(...c.map(p=>p[3])))/c[0][1];
 });
 const current=amp.pop(),median=amp.sort((a,b)=>a-b)[1];
 const f={h:cn(h),d24:both(24),d72:both(72),d96:both(96),self:side(r,24),eff,current,median};
 memo.set(k,f);return f;
}
function pass(ctx,id,n,s,t,when,dir,kind){
 assert(when>t);
 const z=environment(s,t),v=n[0],normal=z.current>=z.median;
 const yes=({B:true,U:true,V:z.d72*dir>=0,T:z.d72*dir>0,H:z.d24*dir>=0,L:z.d96*dir>=0,
   Q:z.eff>=.30&&z.self===dir,N:normal,P:normal&&z.d72*dir>=0,J:!(dir<0&&z.d72>0),X:dir>0,Z:dir<0})[v];
 assert(typeof yes==='boolean');
 decisions.push({...ctx,id,n,s,signal:cn(t),when:cn(when),dir,kind,...z,yes});
 return yes;
}
"""+s[s.index('const band='):]
 s=s.replace(" d.path=v;d.burst=burst;"," d.path=v==='B'?'B':'U';d.burst=burst;d.pass=(...args)=>pass(ctx,id,n,...args);").replace("filter(ctx,id,'GDMUS'.includes(v)?'B'+n.slice(1):n,...args)","filter(ctx,id,'B'+n.slice(1),...args)")
 s=s[:s.index("   if(v==='I'&&tap")]+s[s.index('   if(!maybe&&!d.watch'):]
 s=s[:s.index("  if(t>lo&&t%(5*M)===0)wave")]+s[s.index('  const maybe=plan.signal'):]
 s=s.replace("e.finish(d,hi,'miss y23 y24'.split(' ').includes(label)?","e.finish(d,hi,meta.g==='month'?'月末结算':'miss y23 y24 years'.split(' ').includes(label)?")
 s=s[:s.index("{\n const old=read('peer/short/'")]+"""if(!['years','winter'].includes(label)){
 const old=read('reclaim/out/'+label+'.json');
 for(const n of ['B','B2','U','U2']){
  for(const item of ['accounts','trades']){
   const x=data[item].filter(i=>i.n===n&&i.g===label),y=old[item].filter(i=>i.n===n);
   assert.deepEqual(x,y);
   if(item==='accounts')data.matched+=x.length;else data.matchedTrades+=x.length;
  }
 }
}
assert(!data.orders.length);const output={decisions,accounts:data.accounts,trades:data.trades};
"""+s[s.index('const raw=JSON.stringify(output)'):]
 s=s.replace("path='reclaim/out/'","path='regime/out/'")
 assert 'd.pass=' in s and 'align' in s and "filter(ctx,id,'B'" in s and 'wave=step' not in s
 return s
build('sim.mjs','reclaim/short.mjs',sim,'82dc8c2f0f5d02ce02fac8160d9e420729cba7a7acef8c15b13ad6337097b4de')
print('PASS source and patches 4')
