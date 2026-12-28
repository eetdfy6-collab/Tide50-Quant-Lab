from pathlib import Path
import json,zipfile,datetime as dt,sys,math,subprocess as sp
p=Path(__file__).resolve().parent
def tm(d):return int(dt.datetime.fromisoformat(d+'T00:00:00+08:00').timestamp()*1000)
u=tm('2022-10-01');v=tm('2022-11-01');M=60000
def extract(prior):
 for sym in ['BTC','ETH']:
  prev=json.loads((prior/f'new{sym}.json').read_bytes());candles={}
  for typ,n in [('d',300),('m',100)]:
   full=[]
   for t in range(u,v,M*n):
    end=min(t+n*M,v);lim=(end-t)//M
    b=json.loads((p/'raw'/f'{sym}-{typ}-{end}-{lim}.json').read_bytes())['data'][::-1]
    assert len(b)==lim
    for i,row in enumerate(b):
     assert int(row[0])==t+i*M and row[-1]=='1'
     z=list(map(float,row[1:5 if typ=='m'else 6]))
     assert z[2]<=min(z[0],z[3])and z[1]>=max(z[0],z[3]) and all(math.isfinite(i)for i in z)and z[2]>0
     full.append(z)
   assert len(full)==44640 and len(prev[typ])==44640
   candles[typ]=prev[typ]+full
  rates=[]
  for path,month in [(prior,'10'),(p/'raw','11')]:
   with zipfile.ZipFile(path/f'{sym}-USDT-SWAP-fundingrates-2022-{month}.zip')as z:c=z.read(z.namelist()[0]).decode().splitlines()[1:]
   rates+=sorted([[int(b),float(q)]for s,q,b in map(lambda l:l.split(','),c)if u<=int(b)<=v and s==sym+'-USDT-SWAP'])
  assert [r[0] for r in rates]==list(range(u,v+1,480*M))and prev['fund'][-1]==rates[0]
  candles['fund']=prev['fund']+rates[1:]
  (p/(sym+'.json')).write_text(json.dumps(candles,separators=(',',':')),encoding='utf8')
  print(sym,len(rates),'no trade minutes',sum(z[4]==0 for z in candles['d'][44640:]))
def test(lab):
 s=(p/'month.mjs').read_text(encoding='utf8').split('for(const batch of intervals)')[0]
 s=s.replace('label==="y24"?"2024-01-01":"2025-01-01"','label==="y24"?"2024-01-01":"2022-08-31"')
 s+="""
const start=dt('2022-08-31'),lo=dt('2022-10-01'),end=dt('2022-11-01');
for(const s of pairs){
 const r=read(new URL('./'+s.slice(0,3)+'.json',import.meta.url)),b=x[s];
 for(let t=start;t<end;t+=M){
  const n=(t-start)/M;assert(!b.m.has(t)&&!b.tick.has(t));
  b.m.set(t,[t,...r.m[n]]);b.tick.set(t,[t,...r.d[n]]);
  for(const step of [5*M,H])if((t+M)%step===0){
    const k=t+M-step,vals=Array.from({length:step/M},(_,i)=>b.m.get(k+i*M));
    const row=[k,vals[0][1],Math.max(...vals.map(o=>o[2])),Math.min(...vals.map(o=>o[3])),vals.at(-1)[4]];
    if(step===H)b.hour.set(k,row);
    else {b.five.set(k,row);b.v.set(k,[k,0,0,0,0,vals.reduce((n,o)=>n+b.tick.get(o[0])[5],0)]);}
  }
 }
 for(const [t,rate] of r.fund){
  if(t<=start)continue;
  if(!funds.has(t))funds.set(t,[]);
  assert(!funds.get(t).some(o=>o.s===s));
  funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});b.f.push([t,rate]);
 }
}
for(let t=lo;t<=end;t+=8*H)assert(funds.get(t).length===2);
trial('month',lo,end);
assert(!data.orders.length);
fs.writeFileSync(new URL('./oct.json',import.meta.url),JSON.stringify({accounts:data.accounts,trades:data.trades}));
console.log('ok',data.accounts.length,data.trades.length);
"""
 (p/'oct.mjs').write_text(s,encoding='utf8')
 sp.run(['node','--max-old-space-size=5500',str(p/'oct.mjs'),'all','--winter'],cwd=lab,check=True)
if __name__=='__main__':
 if len(sys.argv)>2:extract(Path(sys.argv[2]))
 test(Path(sys.argv[1]))
