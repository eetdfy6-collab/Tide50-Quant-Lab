from isolate import *
src='guard/nov/flags.py';a=Path(src).read_text('utf8')
a=a.replace('ck(not errors,errors)','ck(not errors,errors)\nflags=[]').replace('  ck(sum(Decimal(v[5]) for v in d)==Decimal(q[5]),(s,"5m mismatch",q[0]))','''  for v in d:
   if Decimal(v[5])==0:flags.append([s,int(v[0]),'zero'])
  if sum(Decimal(v[5]) for v in d)!=Decimal(q[5]):flags.append([s,int(q[0]),'vol'])''').replace('  ck(prices==list(map(Decimal,q[1:5])),(s,"active minute OHLC mismatch",q[0]))','''  if prices!=list(map(Decimal,q[1:5])):flags.append([s,int(q[0]),'ohlc'])''')
a+="""
dates=[]
for t in range(BEGIN,END,DAY):
 if any(t-100*60*M<=k<t+DAY for s,k,why in flags):continue
 if dates and dates[-1][-1]==t:dates[-1][-1]=t+DAY
 else:dates.append([t,t+DAY])
store(ROOT/'clean.json',json.dumps(dict(flags=flags,dates=dates)).encode())
print('PASS clean',len(flags),[(fmt(t),int((h-t)/DAY)) for t,h in dates])
"""
copy(src,'nov/clean.py',a)
for name in ['ageBase.mjs','ageDouble.mjs']:
 src='guard/'+name
 a=Path(src).read_text('utf8').replace('[10,15,25,28,29,30,31]','Array.from({length:31},(_,k)=>k+1)')
 copy(src,'clean'+name,a)
src='guard/validSim.mjs'
a=Path(src).read_text('utf8').replace("if(label==='recent'){assert(until", """if(label==='winter'){
 for(const [lo,hi] of read('guard/nov/clean.json').dates){
  assert(lo>=begin&&hi<=until&&lo<hi);intervals.push(['winter',lo,hi])
 }
}else if(label==='recent'){assert(until""").replace("from './age","from './cleanage").replace("e.finish(d,hi,label==='recent'?", "e.finish(d,hi,label==='winter'?'完整段到期':label==='recent'?")
copy(src,'cleanSim.mjs',a)
print('PASS clean source')
