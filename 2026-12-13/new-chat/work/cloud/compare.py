"""Cross-language consistency test, with only synthetic or already bundled public data."""
import sys, pathlib,json,gzip,subprocess,copy,math
from pathlib import Path
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(src))
import model as m
data=json.loads(gzip.decompress((src/'sample.json.gz').read_bytes()))
def check(a,b,loc=""):
    if isinstance(a,dict):
        assert set(a)==set(b),(loc,a.keys(),b.keys())
        for k,v in a.items():check(v,b[k],loc+'/'+k)
    elif isinstance(a,list):
        assert len(a)==len(b),(loc,len(a),len(b))
        for i,v in enumerate(a):check(v,b[i],loc+'/'+str(i))
    elif isinstance(a,(float,int)):assert math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-10),(loc,a,b)
    else:assert a==b,(loc,a,b)
code="""
import {signal,cycle} from './engine.mjs';
import fs from 'node:fs';
const {bars,steps,ac,rules}=JSON.parse(fs.readFileSync(0,'utf8'));
let result=[];
for(let j=336;j<bars.length;j++)result.push(signal(bars.slice(j-336,j)));
for(const [t,inds,quotes] of steps)for(const a of ac)cycle(a,t,inds,quotes,rules);
console.log(JSON.stringify({result,ac}));
"""
bars=data['data']['SOLUSDT']['bars'][-2500:]
v=[m.indicators(bars[i-336:i]) for i in range(336,len(bars))]
steps=[];ac=[m.account(k) for k in ('breakout','base')]
for i in range(336,336+2160):
    t=data['data']['BTCUSDT']['bars'][i][0]
    inds={s:m.indicators(data['data'][s]['bars'][i-336:i]) for s in m.SYMS}
    for obj in inds.values():
        for k in ['range','mid','pullback']:del obj[k]
    prices={s:data['data'][s]['bars'][i][1] for s in m.SYMS}
    steps.append((t,inds,prices))
payload=dict(bars=bars,steps=steps,ac=ac,rules=data['rules'])
res=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],input=json.dumps(payload).encode(),cwd=here))
for exp,got in zip(v,res['result']):
    check({k:exp[k] for k in got},got)
for t,i,p in steps:
    for a in ac:m.cycle(a,t,i,p,data['rules']);m.mark(a,t,p,True)
check(ac,res['ac'])
print(len(v),'indicators,',len(steps),'hourly scenarios in two accounts and', sum(len(a['ledger']) for a in ac),'trades match')

