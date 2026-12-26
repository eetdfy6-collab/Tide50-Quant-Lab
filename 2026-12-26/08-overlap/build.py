from prepare import *
assert sha(Path('研究约定.md').read_bytes())=='378380beb2d777140703ba6751d0605db7800a872a16a264480b3b529ef2d81f'
def change(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
for p in [Path('base/regime.mjs'),Path('base/events.mjs'),*sorted(Path('base/src').glob('*.mjs'))]:
 n=p.relative_to('base').as_posix()
 old=s=p.read_text(encoding='utf8')
 if n=='src/inputs.mjs':
  s=change(s,':to;\nconst nov1',":extent();\nfunction extent(){return process.argv.includes('--fresh')?JSON.parse(fs.readFileSync(new URL('../fresh/BTC.json',import.meta.url))).end:to}\nconst nov1")
  s=change(s,"console.log('INPUT'", """if(until>to){
 const prev=date('12-24')+21*H;
 for(const s of pairs){
  const b=x[s],z=JSON.parse(fs.readFileSync(new URL('../fresh/'+s.slice(0,3)+'.json',import.meta.url)));
  assert(z.start<=to-H&&z.end===until&&until%Q===0&&z.m.length===z.deals.length&&z.start+z.m.length*M===until);
  for(let t=z.start;t<until;t+=M){
   for(const [k,a] of [['m',z.m],['tick',z.deals]]){
    const row=[t,...a[(t-z.start)/M]];
    assert(row.every(Number.isFinite)&&row[3]>0&&row[3]<=Math.min(row[1],row[4])&&row[2]>=Math.max(row[1],row[4]));
    if(t<prev)assert.deepEqual(b[k].get(t),row);else b[k].set(t,row)
   }
  }
  for(let t=prev;t<until;t+=FIVE){
   b.five.set(t,aggregate(collect(b.m,t,M,5),t));
   b.v.set(t,[t,0,0,0,0,collect(b.tick,t,M,5).reduce((sum,r)=>sum+r[5],0)]);
   if(t%H===0&&t+H<=until)b.hour.set(t,aggregate(collect(b.m,t,M,60),t));
  }
  for(const [t,rate] of z.f){
   if(t<prev)continue;
   assert(t<=until&&Number.isFinite(rate));
   if(!funds.has(t))funds.set(t,[]);
   assert(!funds.get(t).some(v=>v.s===s));
   funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});
   b.f.push([t,rate])
  }
 }
}
console.log('INPUT'""")
 if n=='src/engine.mjs':
  s="import {signals,regimes} from '../wave.mjs';\n"+s
  s=change(s,'const overlay=',"const wave=!!config.wave,overlay=")
  s=change(s,'trades.push({s:p.s','trades.push({reserved:p.reserved,tag:p.tag,s:p.s')
  s=change(s,'hasRange=overlay&&rangeTimes.has(t);','hasRange=wave&&signals.has(t)||overlay&&rangeTimes.has(t);')
  s=change(s,'const a=ind[s];if(!a.code[id]',"if(config.solo||config.switch&&regimes.get(t)[s])return false;\n    const a=ind[s];if(!a.code[id]")
  start=s.index('  if(hasRange){');end=s.index('  const submitted=',start)
  s=s[:start]+"""  if(hasRange){
   const rt=Math.floor(t/(5*M))*5*M;
   if(t>=rt+delay*M&&t<rt+5*M){
    for(const c of signals.get(bar)||[]){
     if(c.bar!==rt||rt<lo||config.sweep&&!c.box.crossed||config.volume&&c.ratio<1||config.flat&&!c.flat)continue;
     const key=c.s+'/'+rt;
     setups.add(key);
     if(offers.has(c.s)||pos.has(c.s)||queue.has(c.s)||used[c.s]===rt)continue;
     if(rt===bar&&want.includes(c.s))continue;
     offers.set(c.s,c);
    }
   }
  }
"""+s[end:]
  s=change(s,'const state=decision(i,d,kind,config.model);','const state=decision(source.wave?sig.get(bar)[s]:i,d,kind,config.model);')
  s=change(s,'const rest=ordinary&&state.rest;',"""const reserved=+([...pos.values()].some(z=>z.d===d)||submitted.some(([z])=>z.d===d));
   if(config.block&&reserved){blocked.add(s+bar);continue}
   const rest=ordinary&&(state.rest||config.makerAll)||kind==='range'&&config.makerW;""")
  s=change(s,':edge+d*.25*i.atr',':i.box.limit')
  s=change(s,'let budget=.05*eq*lev;', 'let budget=(config.half&&reserved?.025:.05)*eq*lev;')
  s=change(s,'const p={s,d,q,N,state,','const p={reserved,tag:regimes.get(bar)[s]?1:0,s,d,q,N,state,')
  s=change(s,'if(d*(b[4]-b[1])<=0)continue;',"""if(d*(b[4]-b[1])<=0){if(kind==='range'&&!filters.has(s+'/'+i.bar))mark(i,s,'turn');continue}""")
  s=change(s,'if(rest)submitted.push([p,i,r]);',"""if(rest&&range)mark(i,s,'queue');
   if(rest)submitted.push([p,i,r]);""")
 write(n,s)
 if s!=old:write(n+'.diff',''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),'base/'+n,n)))
print('PASS engine',sha(Path('src/engine.mjs').read_bytes()))
