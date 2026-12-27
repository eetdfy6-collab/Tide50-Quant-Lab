from pathlib import Path
import hashlib,difflib
root=Path('momentum');(root/'out').mkdir(exist_ok=True)
def gen(old,new,edits):
 a=b=Path(old).read_text('utf8')
 for k,v in edits:
  assert b.count(k)==1,k
  b=b.replace(k,v)
 for f,s in [(new,b),(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),old,new)))]:
  p=root/f
  if not p.exists() or ('--generate' in __import__('sys').argv):p.write_bytes(s.encode())
  assert p.read_bytes()==s.encode()
 print(old,hashlib.sha256(a.encode()).hexdigest()[:16],new,hashlib.sha256(b.encode()).hexdigest()[:16])
a=Path('lab/src/strengthinput.mjs').read_text('utf8')
gen('lab/src/strengthinput.mjs','input.mjs',[
 (a.splitlines()[4],a.splitlines()[4].replace("'..','..','prior'","'..','prior'")),
 ("../../prior/archive","../prior/archive"),("const janfeb=process.argv","const hold23=process.argv.includes('--hold23'),janfeb=hold23||process.argv"),
 ("begin=janfeb?","begin=hold23?Date.parse('2023-11-01T00:00:00+08:00'):janfeb?"),
 ("until=janfeb?","until=hold23?Date.parse('2023-12-31T00:00:00+08:00'):janfeb?"),
 ("path.resolve(janfeb?","path.resolve(hold23?'momentum/hold23':janfeb?"),
 *[(x,x.replace('../../prior/fresh','../prior/fresh')) for x in a.splitlines() if '../../prior/fresh' in x]])
for name in ['reference.mjs','A2.mjs']:
 a=Path('followup',name).read_text('utf8')
 gen('followup/'+name,name,[
 ("  const w=d.deferred[s];","""  const test=d.test[s];
  if(test&&test.bar+6*M===t){
   delete d.test[s];
   const dir=test.code.B,level=dir>0?test.high:test.low,cl=d.closedPrice(s,t-M),px=quotes[s].price;
   const log=d.diag.find(x=>x.s===s&&x.signal===test.bar);
   ok(log&&test.bar===i.bar&&!d.positions[s]&&!offers.has(s)&&!d.queue[s]);
   log.cl5=cl;log.px6=px;
   log.result=dir*(cl-level)<=0?'noBreak':dir*(px-level)<=0?'lost':
     dir*(px-cl)>.5*test.atr?'drift':enter(d,s,t,{...test,close:cl,reference:cl},rules[s]);
   log.blocked=log.result!=='管理持仓';
  }
  const w=d.deferred[s];"""),
 (next(l for l in a.splitlines() if 'const blocked=' in l),"""     const defer=v==='T'&&a.crowded;
     const blocked=(v==='S'&&!a.mom)||(a.crowded&&(v==='H'||(v==='C'&&!(a.mom&&a.peer))||(v==='M'&&!a.mom)||(v==='P'&&!a.peer)));"""),
 ("risk:a.risk,crowded:a.crowded});","risk:a.risk,crowded:a.crowded,mom:a.mom,peer:a.peer,atr:a.atr,defer});\n     if(defer){d.test[s]=a;d.used[s]=a.bar;continue}")
 ])
gen('followup/study.mjs','study.mjs',[
 ("'../lab/src/strengthinput.mjs'","'./input.mjs'"),
 ("const label=['janfeb'","const label=['hold23','janfeb'"),
 ("['O','D','H','F','B']","['O','H','M','P','C','T','S']"),
 ("   i.crowded=room>0&&room<2*i.risk;","""   i.crowded=room>0&&room<2*i.risk;
   const other=pairs.find(v=>v!==s);
   const cl=(coin,u)=>x[coin].m.get(u-M)[4];
   i.mom=[0,5,10].every(j=>d*(cl(s,t-j*M)-cl(s,t-(j+5)*M))>0);
   i.peer=d*(cl(other,t)-cl(other,t-Q))>0;"""),
 ("arm:v,lastFlat:","arm:v,test:{},lastFlat:"),
 ("if(!maybe&&!Object.keys(d.orders)","if(!maybe&&!Object.keys(d.test).length&&!Object.keys(d.orders)"),
 ("const old=read('out/extra_'+label","const old=read('followup/out/'+label"),
 ("['O','O2']","['O','O2','H','H2']"),
 ("{\n const old=read","if(label!=='hold23'){\n const old=read"),
 ("path='followup/out/'","path='momentum/out/'")])
