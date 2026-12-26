from pathlib import Path
import difflib,hashlib
p=Path('measure.mjs')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='2d3799d761afee17f366551b936a4c89b51bbc7c7548465831b6568319ab5f6f'
old=p.read_text('utf8')
a=old.replace("const names=['A','R','H','V','D','J','C','U','M'];","""const names=['W','Y'];
const allow=new Map(),tracking=[];
for(const z of features){
 const arrival=z.t+Q;
 const cur=timetable.get(arrival)?.[z.s];
 if(!cur||cn(arrival)===cn(Date.parse(z.lo.replace(' ','T')+':00+08:00')+15*day))continue;
 assert(cur.bar===arrival);
 const d=z.d,accept=cur.code.B?'other':d*cur.trend<0?'against':d*(cur.close-z.E)<=0?'lost':d*(cur.close-z.C)<=0?'stalled':'ok';
 const high=d*(cur.close-(d>0?z.high:z.low))>0;
 tracking.push({k:z.key,arrival:cn(arrival),original:z.C,newRef:cur.close,age:z.age,accept,high,moveBP:1e4*d*(cur.close/z.C-1)});
 if(accept!=='ok')continue;
 const next={...cur,code:{B:d},type:{B:'retest'},edges:{B:z.E},start:{B:z.originMs}};
 allow.set(key(z.s,arrival),{next,high});
}
output(label+'-gate',tracking);""")
a=a.replace("const maybe=t-lastQ>=M&&t-lastQ<5*M&&pairs.some(s=>inds[s].code.B);","const maybe=t-lastQ>=M&&t-lastQ<5*M&&pairs.some(s=>inds[s].code.B||allow.has(key(s,lastQ)));")
a=a.replace("if(i.type.B!=='retest'||byKey.get(key(s,lastQ)).accept[n[0]])return i;", """const late=allow.get(key(s,lastQ));
    if(late&&(n[0]==='W'||late.high)){
     assert(!i.code.B&&t>=late.next.bar+M);
     return late.next;
    }
    if(i.type.B!=='retest')return i;""")
a=a.replace("const k=key(o.s,o.signal);","const k=key(o.s,o.reason==='retest'?o.signal-Q:o.signal);")
a=a.replace("if(o.reason==='retest')assert(byKey.get(k).accept[n[0]]&&byKey.get(k).originMs===o.setup);","""if(o.reason==='retest'){
    const z=byKey.get(k);assert(z.originMs===o.setup&&o.t>=z.t+Q+M);
    const current=x[z.s].m.get(o.signal-M)[4];
    assert(z.d*(current-z.C)>0&&z.d*(current-z.E)>0);
    if(n[0]==='Y')assert(z.d*(current-(z.d>0?z.high:z.low))>0);
   }""")
a=a.replace("label+'-orders'","label+'-later-orders'").replace("label+'-accounts'","label+'-later-accounts'")
Path('wait.mjs').write_bytes(a.encode())
Path('wait.patch').write_bytes(''.join(difflib.unified_diff(old.splitlines(True),a.splitlines(True),'measure.mjs','wait.mjs')).encode())
print('PASS wait code',hashlib.sha256(Path('wait.mjs').read_bytes()).hexdigest())
