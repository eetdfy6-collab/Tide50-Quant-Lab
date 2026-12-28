from replay import *
import statistics
src=P(sys.argv[1]).resolve()
cloud=P(sys.argv[2]).resolve()
b=(src/'range27/skip.mjs').read_bytes()
t=b.decode().split('for(const batch of intervals)')[0].replace("['LG','LGB','LGR','LGM','LGD','LGN']","['LG','LGM']")
t+="""
for(const batch of intervals)if(batch[0]==='dev'||batch[0]==='check')trial(...batch);
trial('carry',begin,dt('2026-12-01'));
assert(data.accounts.length===47*4);
const ref=read('range27/out/carry.json');
for(const group of ['accounts','trades']){
 const a=data[group].filter(x=>x.g==='carry'),b=ref[group].filter(x=>runs.includes(x.n));
 assert.deepEqual(a,b);
}
console.log('PASS full carry and cost replay',data.trades.filter(x=>x.g==='carry').length);
fs.writeFileSync(process.argv[4],JSON.stringify({out:data.accounts,records:data.trades}),{flag:'wx'});
"""
put('resets.patch',''.join(difflib.unified_diff(b.decode().splitlines(True),t.splitlines(True),fromfile='a/range27/skip.mjs',tofile='b/range27/skip.mjs')).encode())
for rel in ('../reference/origin.mjs','../fade/valid.mjs','./shortBase.mjs','./shortDouble.mjs'):
 t=t.replace("'"+rel+"'","'"+(src/'range27'/rel).resolve().as_uri()+"'")
with tempfile.TemporaryDirectory() as d:
 f=P(d)/'reset.mjs'
 f.write_bytes(t.encode())
 assert f.read_bytes()==t.encode()
 subprocess.run(['node','--max-old-space-size=5500',str(f),'all','--fresh',str(P(d)/'data.json')],cwd=src,check=True)
 payload=json.loads((P(d)/'data.json').read_bytes())
orig=json.loads((cloud/'main.json').read_bytes())
result=[];rows=[]
for mode in ['A','A2','LG','LG2','LGM','LGM2']:
 obj=orig if mode.startswith('A') else payload
 begin=len(rows)
 for r in obj['out']:
  if r['g'] not in ('dev','check') or r['n']!=mode:continue
  ts=[s for s in obj['records'] if s['id']==r['id']]
  assert len(ts)==r['count'] and abs(sum(x['net'] for x in ts)-r['net'])<1e-6
  wins=sum(x['net']>0 for x in ts)
  assert wins==r.get('win',r.get('w'))
  rows.append(dict(mode=mode,start=r.get('lo',r.get('start')),end=r.get('hi',r.get('end')),trades=len(ts),wins=wins,balance=100+r['net'],drawdown=r['dd']))
 part=rows[begin:];assert len(part)==46 and len({x['start'] for x in part})==46
 if not begin:base=part
 assert [(q['start'],q['end']) for q in base]==[(q['start'],q['end']) for q in part]
 eq=[q['balance'] for q in part];count=sum(x['trades']for x in part);wins=sum(x['wins']for x in part)
 s=dict(mode=mode,trades=count,wins=wins,win=100*wins/count,profitable=sum(x>100 for x in eq),flat=sum(x==100 for x in eq),inactive=sum(x['trades']==0 for x in part),median=statistics.median(eq),worst=min(eq),better=sum(x>y['balance'] for x,y in zip(eq,base)))
 result.append(s);print('PASS',s)
put('windows.csv',table(rows));put('windows-summary.csv',table(result))
put('windows-trades.csv',table([dict(x,origin=x.get('origin','')) for x in payload['records'] if x['g'] in ('dev','check')]))
print('PASS 46 windows paired',len(rows),'rows',digest(b))
