from pathlib import Path
import sys,difflib
root=Path('peer')
(root/'delay').mkdir(exist_ok=True)
def make(src,dst,b):
 a=(root/src).read_text('utf8')
 assert a!=b
 for k,v in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'peer/'+src,'peer/'+dst)))]:
  f=root/k
  if '--write' in sys.argv:f.write_bytes(v.encode())
  assert f.read_bytes()==v.encode()
for name in ('Base','Double'):
 src='test'+name+'.mjs'
 a=(root/src).read_text('utf8').replace(' if(dir===1){\n  const status=d.filter',' if(dir===1&&!i.released){\n  const status=d.filter')
 a=a.replace("  if(status!=='pass')return status;","""  if(status!=='pass')return status;
  if(s==='BTCUSDT'&&'HQK'.includes(d.delay)){
   ok(!d.watch);
   d.watch={i,t,stop,edge,px,raw:quote.trade};d.used[s]=i.bar;
   return '延时观察';
  }""")
 a=a.replace("  if(s==='BTCUSDT'&&d.probe){","""  if(s==='BTCUSDT'&&d.watch){
   const p=d.watch,last=d.closedPrice(s,t),now=quotes[s].price;
   let why=null;
   if(i.bar>p.i.bar&&i.code.B||d.positions[s]||offers.has(s)||queue.has(s))why='冲突';
   else if(i.trend<0)why='趋势';
   else if(candles[s][3]<=p.stop||now<=p.stop)why='失效';
   else if(t===p.t+H){
    if(last<=p.edge||now<=p.edge)why='跌回';
    else if(d.delay==='Q'&&!d.together(t))why='不同步';
    else why=enter(d,s,t,{...p.i,close:last,released:true},rules[s]);
   }
   if(why){d.logWatch(p,t,why);delete d.watch}
  }
  if(s==='BTCUSDT'&&d.probe){""")
 assert 'd.logWatch' in a and '!i.released' in a and 'd.watch={' in a
 make(src,'delay'+name+'.mjs',a)
a=(root/'supp.mjs').read_text('utf8').replace("from './test","from './delay")
a=a.replace("Array.from('AXYZPLNBTEJCWR')","Array.from('ABHQK')").replace("const tests=[];","const tests=[],history=[];")
a=a.replace(" d.filter=(...args)=>filter(ctx,id,n,...args);",""" d.delay=v;
 d.filter=(...args)=>filter(ctx,id,v==='K'?'B'+n.slice(1):n,...args);
 d.together=t=>pairs.every(s=>closed(s,t)>closed(s,t-H));
 d.logWatch=(p,t,why)=>history.push({...ctx,n,id,signal:cn(p.i.bar),setup:cn(p.i.start.B),initial:cn(p.t),finish:cn(t),stop:p.stop,edge:p.edge,raw:p.raw,why});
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
a=a.replace('const output={tests,trials:',"const output={history,trials:").replace("path='peer/'","path='peer/delay/'")
make('supp.mjs','delay.mjs',a)
print('PASS delayed source')
