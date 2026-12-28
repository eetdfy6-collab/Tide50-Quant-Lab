from pathlib import Path
import sys,subprocess as sp,json,datetime as dt,zipfile,math
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
M=60000;dtm=lambda d:int(dt.datetime.fromisoformat(d+'T00:00:00+08:00').timestamp()*1000)
u=dtm('2022-08-08');v=dtm('2022-08-31')
if '--pack' in sys.argv:
 for s in ['BTC','ETH']:
  a={}
  for typ,n in [('d',300),('m',100)]:
   full=[]
   for t in range(u,v,M*n):
    end=min(t+n*M,v);lim=(end-t)//M
    b=json.loads((p/'raw'/f'{s}-{typ}-{end}-{lim}.json').read_bytes())['data'][::-1]
    assert len(b)==lim
    for i,row in enumerate(b):
     assert int(row[0])==t+i*M and row[-1]=='1'
     z=list(map(float,row[1:5 if typ=='m'else 6]))
     assert z[2]<=min(z[0],z[3])and z[1]>=max(z[0],z[3]) and all(math.isfinite(i)for i in z)
     full.append(z)
   assert len(full)==(v-u)//M
   a[typ]=full
  f=next((lab/'fade/raw').glob(s+'*fundingrates-2022-08.zip'))
  with zipfile.ZipFile(f)as z:c=z.read(z.namelist()[0]).decode().splitlines()[1:]
  a['fund']=sorted([[int(b),float(q)]for sym,q,b in map(lambda l:l.split(','),c)if u<=int(b)<=v and sym==s+'-USDT-SWAP'])
  assert [r[0]for r in a['fund']]==list(range(u,v+1,480*M))
  (p/('extra'+s+'.json')).write_text(json.dumps(a,separators=(',',':')))
z=(p/'run.mjs').read_text(encoding='utf8')
before=z.index('for(const batch of intervals)')
z=z[:before]+"""
assert(until===dt('2022-08-08'));
const end=dt('2022-08-31');
for(const s of pairs){
 const r=read(new URL('./extra'+s.slice(0,3)+'.json',import.meta.url)),b=x[s];
 for(let t=until;t<end;t+=M){
  const n=(t-until)/M;
  assert(!b.m.has(t)&&!b.tick.has(t));
  b.m.set(t,[t,...r.m[n]]);b.tick.set(t,[t,...r.d[n]]);
  for(const step of [5*M,H])if((t+M)%step===0){
    const k=t+M-step,vals=Array.from({length:step/M},(_,i)=>b.m.get(k+i*M));
    const row=[k,vals[0][1],Math.max(...vals.map(o=>o[2])),Math.min(...vals.map(o=>o[3])),vals.at(-1)[4]];
    if(step===H)b.hour.set(k,row);
    else {b.five.set(k,row);b.v.set(k,[k,0,0,0,0,vals.reduce((n,o)=>n+b.tick.get(o[0])[5],0)]);}
  }
 }
 for(const [t,rate] of r.fund){
  if(!funds.has(t))funds.set(t,[]);
  const old=funds.get(t).find(y=>y.s===s);
  if(old){near(old.rate,rate);continue;}
  funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});b.f.push([t,rate]);
 }
}
for(let t=until;t<=end;t+=8*H)assert(funds.get(t).length===2);
trial('external',until,end);
assert(!data.orders.length);
fs.writeFileSync(new URL('./external.json',import.meta.url),JSON.stringify({accounts:data.accounts,trades:data.trades}));
console.log('external',data.accounts.length,data.trades.length);
"""
z=z.replace('refresh(lo,hi);const roll','refresh(begin,hi);const roll')
z=z.replace('accounts=runs.map(n=>build(n,ctx,lo,hi))',"accounts=runs.filter(n=>['LG','LGguard','LGcheck','LGshield'].includes(n.replace(/2$/,''))).map(n=>build(n,ctx,lo,hi))")
(p/'external.mjs').write_text(z,encoding='utf8')
sp.run(['node','--max-old-space-size=5100',str(p/'external.mjs'),'all','--winter'],cwd=lab,check=True)
