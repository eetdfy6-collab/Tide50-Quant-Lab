from init import *
import difflib
def rep(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
for n in ['inputs.mjs','source-signals.mjs','reference.mjs','engine.mjs','offers.mjs','range.mjs','test100.mjs']:
 src='sim/'+n if n!='test100.mjs' else n
 a=Path(src).read_text('utf8');s=a
 if n=='inputs.mjs':
  s=rep(s,'export const fresh=',"export const nov=process.argv.includes('--nov');\nexport const fresh=nov||")
  s=rep(s,'begin=fresh?', "begin=nov?Date.parse('2025-11-01T00:00:00+08:00'):fresh?")
  s=rep(s,'until=fresh?', "until=nov?Date.parse('2025-12-01T00:00:00+08:00'):fresh?")
  s=rep(s,"home,fresh?'../new'", "home,nov?'../nov':fresh?'../new'")
 if n=='source-signals.mjs':s=rep(s,"if(!process.argv.includes(\"--new\")","if(!process.argv.includes('--nov')&&!process.argv.includes(\"--new\")")
 if n=='range.mjs':s=rep(s,'high,mid,crossed','high,mid,crossed,extreme:d>0?last[3]:last[2]')
 if n=='engine.mjs':
  s=rep(s,'((edge-d*.25*i.atr)/r.tick)','(((config.wick?i.box.extreme:edge)-d*.25*i.atr)/r.tick)')
  s=rep(s,'[30,100].includes(lev)','lev===100')
 if n=='test100.mjs':
  s=s.replace("'./sim/","'./")
  s=rep(s,"from './inputs.mjs';","from './inputs.mjs';\nimport {nov} from './inputs.mjs';")
  s=rep(s,"group=fresh?", "group=nov?'nov':fresh?")
  s=rep(s,"'..','out'", "'..','out2'")
  s=rep(s,"const models=['A','T','S','AT','AS','X','Y'];","""const models=['A','T','S','AT','AS','W','AW'];
if(group==='hist'||group==='fresh'){
 for(let m=(group==='hist'?6:1);m<=(group==='hist'?11:2);m++){
  const t=i=>date(String(i).padStart(2,'0')+'-01');
  segments.push(['m'+String(m).padStart(2,'0'),t(m),t(m+1)]);
 }
}""")
  s=rep(s,"simulate(id==='A'?'B':id,l,h,100,fee,slip,delay)","simulate(id==='A'?'B':id.replace('W','S'),l,h,100,fee,slip,delay,{wick:id.endsWith('W')})")
  s=rep(s,"if(!fresh&&id==='A')","if(period.startsWith('m')&&!(fee===5&&delay===1))continue;\n if(!fresh&&id==='A'&&!period.startsWith('m'))")
  s=rep(s,"const {stat:r,trades:t,dayEq,counts:u}=run", "if(period.startsWith('m')&&!(fee===5&&delay===1))continue;\n const {stat:r,trades:t,dayEq,counts:u}=run")
  s=rep(s,"['S','AS','Y'].includes(id)","['S','AS','W','AW','Y'].includes(id)")
  s=rep(s,'other:p.other,reversal:',"extreme:p.box?.extreme,other:p.other,reversal:")
  s=rep(s,"for(const id of ['A','T','S','AT','AS'])","for(const id of ['A','W','AW'])")
  s=rep(s,"for(const id of models){","for(const id of (period.startsWith('m')||nov?models:['A','S','AS','W','AW'])){")
 store('wick/'+n,s.encode())
 store('wick/'+n+'.diff',''.join(difflib.unified_diff(a.splitlines(True),s.splitlines(True),src,'wick/'+n)).encode())
print('PASS amended model and source diff')
