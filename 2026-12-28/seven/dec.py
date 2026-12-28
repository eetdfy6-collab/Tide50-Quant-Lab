from exp import *
from datetime import datetime
import zipfile,math
def tm(t):return int(datetime.fromisoformat(t+'T00:00:00+08:00').timestamp()*1000)
lo=tm('2022-12-01');end=tm('2023-01-01');M=60000;raw=root/'fresh'/'raw'
for sym in ['BTC','ETH']:
 old=json.loads((src/('nov'+sym+'.json')).read_bytes());c={}
 for typ,n in [('d',300),('m',100)]:
  bars=[]
  for t in range(lo,end,M*n):
   stop=min(t+n*M,end);lim=(stop-t)//M
   a=json.loads((raw/f'{sym}-{typ}-{stop}-{lim}.json').read_bytes())['data'][::-1]
   assert len(a)==lim
   for i,row in enumerate(a):
    assert int(row[0])==t+i*M and row[-1]=='1'
    z=list(map(float,row[1:5 if typ=='m'else 6]))
    assert 0<z[2]<=min(z[0],z[3])and z[1]>=max(z[0],z[3])and all(map(math.isfinite,z))
    bars.append(z)
  assert len(bars)==44640
  c[typ]=old[typ][-46080:]+bars
 rates=[]
 for path,month in [(root.parent/'nov'/'raw','2022-12'),(raw,'2023-01')]:
  with zipfile.ZipFile(path/f'{sym}-USDT-SWAP-fundingrates-{month}.zip')as z:data=z.read(z.namelist()[0]).decode().splitlines()[1:]
  rates+=sorted([[int(b)//M*M,float(q)]for s,q,b in map(lambda l:l.split(','),data)if lo<=int(b)//M*M<=end and s==sym+'-USDT-SWAP'])
 assert len({t for t,q in rates})==len(rates)and rates[0][0]==lo and rates[-1][0]==end and rates[0]==old['fund'][-1]
 c['fund']=rates
 (root/('dec'+sym+'.json')).write_text(json.dumps(c,separators=(',',':')),encoding='utf8')
 print(sym,len(rates),'nonstandard',[(str(datetime.fromtimestamp(t/1000)),r)for t,r in rates if t%(480*M)],'zero',sum(r[4]==0 for r in c['d'][-44640:]),flush=True)
s=(src/'testnov.mjs').read_text(encoding='utf8').replace('2022-12-01','2023-01-01').replace('2022-11-01','2022-12-01').replace('2022-10-01','2022-10-30').replace("new URL('./nov'+","new URL('./dec'+").replace("for(let t=lo;t<=end;t+=8*H)assert(funds.get(t).length===2);","for(const s of pairs)assert(funds.get(lo).some(v=>v.s===s)&&funds.get(end).some(v=>v.s===s));")
(root/'decbase.mjs').write_text(s,encoding='utf8')
run('dec',sys.argv[1])
