from pathlib import Path
import sys,difflib
root=Path('peer')
(root/'short').mkdir(exist_ok=True)
def make(src,dst,b):
 a=(root/src).read_text('utf8')
 assert a!=b
 for k,v in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'peer/'+src,'peer/'+dst)))]:
  f=root/k
  if '--write' in sys.argv:f.write_bytes(v.encode())
  assert f.read_bytes()==v.encode()
for name in ('Base','Double'):
 src='test'+name+'.mjs'
 a=(root/src).read_text('utf8')
 key=' const n=++d.entries;'
 a=a.replace(key,""" if(dir===-1&&s==='ETHUSDT'&&kind==='fast'&&!i.released&&'FGD'.includes(d.path)){
  const candidate={i,t,edge,quote:px};
  d.used[s]=i.bar;
  if(d.path==='D'){ok(!d.watch);d.watch=candidate;return '等待';}
  d.logWatch(candidate,t,'过滤');return '过滤';
 }
"""+key,1)
 a=a.replace("  if(s==='BTCUSDT'&&d.probe){","""  if(s==='ETHUSDT'&&d.watch&&t===d.watch.i.bar+6*M){
   const p=d.watch,last=d.closedPrice(s,t-M),now=quotes[s].price;
   const lead=d.closedPrice('BTCUSDT',t-M)<d.closedPrice('BTCUSDT',p.i.bar);
   const why=d.positions[s]||offers.has(s)?'冲突':
    last>=p.edge||now>=p.edge?'收回':
    !lead?'不同步':
    p.i.close-now>.5*p.i.atr?'追价':
    enter(d,s,t,{...p.i,released:true},rules[s]);
   d.logWatch(p,t,why);delete d.watch;
  }
  if(s==='BTCUSDT'&&d.probe){""")
 assert 'd.logWatch' in a and '!i.released' in a
 make(src,'short'+name+'.mjs',a)
a=(root/'supp.mjs').read_text('utf8').replace("from './test","from './short")
a=a.replace("Array.from('AXYZPLNBTEJCWR')","Array.from('ABFGD')").replace("const tests=[];","const tests=[],history=[];")
a=a.replace(" d.filter=(...args)=>filter(ctx,id,n,...args);",""" d.path=v;
 d.filter=(...args)=>filter(ctx,id,'GD'.includes(v)?'B'+n.slice(1):n,...args);
 d.logWatch=(p,t,why)=>history.push({...ctx,n,id,signal:cn(p.i.bar),initial:cn(p.t),finish:cn(t),edge:p.edge,initialPx:p.quote,close:p.i.close,atr:p.i.atr,why});
""")
a=a.replace('if(!maybe&&!d.probe','if(!maybe&&!d.watch&&!d.probe')
a=a.replace('for(const st of accounts)record(st,hi,table,registry);',"""for(const st of accounts){
 if(st.d.watch)st.d.logWatch(st.d.watch,hi,'到期');
 record(st,hi,table,registry);
}""")
a=a[:a.index("if(label==='miss'){\n const old")]+"""{
 const old=read('peer/'+(label.startsWith('y')?'':'out/')+label+'.json');
 for(const n of ['A','B','A2','B2']){
  for(const item of ['accounts','trades'])assert.deepEqual(data[item].filter(i=>i.n===n),old[item].filter(i=>i.n===n));
 }
}
"""+a[a.index('assert(!data.orders.length);const output='):]
a=a.replace('const output={tests,trials:',"const output={history,trials:").replace("path='peer/'","path='peer/short/'")
make('supp.mjs','short.mjs',a)
print('PASS short source')
