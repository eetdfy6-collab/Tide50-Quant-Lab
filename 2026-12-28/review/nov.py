from pathlib import Path
import json,sys,re,math,zipfile,subprocess,datetime as dt
p=Path(__file__).resolve().parent
def time(d):return int(dt.datetime.fromisoformat(d+'T00:00:00+08:00').timestamp()*1000)
lo=time('2022-11-01');end=time('2022-12-01');M=60000
def build(raw):
 for sym in ['BTC','ETH']:
  old=json.loads((p/(sym+'.json')).read_bytes());c={}
  for typ,n in [('d',300),('m',100)]:
   bars=[]
   for t in range(lo,end,M*n):
    stop=min(t+n*M,end);lim=(stop-t)//M
    a=json.loads((raw/f'{sym}-{typ}-{stop}-{lim}.json').read_bytes())['data'][::-1]
    assert len(a)==lim
    for i,row in enumerate(a):
     assert int(row[0])==t+i*M and row[-1]=='1'
     z=list(map(float,row[1:5 if typ=='m'else 6]))
     assert 0<z[2]<=min(z[0],z[3])and z[1]>=max(z[0],z[3]) and all(math.isfinite(i)for i in z)
     bars.append(z)
   assert len(bars)==43200 and len(old[typ])==89280
   c[typ]=old[typ][-44640:]+bars
  rates=[]
  for path,month in [(Path(sys.argv[3]),'11'),(raw,'12')]:
   with zipfile.ZipFile(path/f'{sym}-USDT-SWAP-fundingrates-2022-{month}.zip')as z:data=z.read(z.namelist()[0]).decode().splitlines()[1:]
   rates+=sorted([[int(b)//M*M,float(q)]for s,q,b in map(lambda l:l.split(','),data)if lo<=int(b)<=end+1000 and int(b)%M in [0,1000] and s==sym+'-USDT-SWAP'])
  assert [r[0]for r in rates]==list(range(lo,end+1,480*M)) and old['fund'][-1]==rates[0]
  c['fund']=[r for r in old['fund']if r[0]>=time('2022-10-01')]+rates[1:]
  (p/('nov'+sym+'.json')).write_text(json.dumps(c,separators=(',',':')),encoding='utf8')
  print(sym,len(rates),'zero volume',sum(v[4]==0 for v in c['d'][44640:]))
if len(sys.argv)>2:build(Path(sys.argv[2]))
s=(p/'aoct.mjs').read_text(encoding='utf8')
s=re.sub('const runs=.*',"const runs=['LGguard','LGtriple'].flatMap(n=>[n,n+'2']);",s)
s=s.replace("dt('2022-11-01')","dt('2022-12-01')").replace("dt('2022-10-01')","dt('2022-11-01')").replace('2022-08-31','2022-10-01').replace("new URL('./'+s.slice(0,3)","new URL('./nov'+s.slice(0,3)").replace("new URL('./aoct.json'","new URL('./nov.json'")
assert '2022-10-01' in s and 'nov.json' in s
(p/'nov.mjs').write_text(s,encoding='utf8')
subprocess.run(['node','--max-old-space-size=5500',str(p/'nov.mjs'),'all','--winter'],cwd=sys.argv[1],check=True)

