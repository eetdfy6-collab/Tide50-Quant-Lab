from tickaudit import *
import math
def harvest():
 allrows={};target=p/'cache';target.mkdir(exist_ok=True)
 for f in sorted(p.glob('events_*.json')):
  for k,a in json.loads(f.read_bytes()).items():
   cache=target/(k+'.json')
   if cache.exists():
    allrows[k]=json.loads(cache.read_bytes());continue
   u=a['t'];v=u+M;s=a['s'];date=a['date'][:10]
   d=p/(s+'-'+date+'.zip')
   if not d.exists():print('missing',d.name);continue
   rows=[]
   with zipfile.ZipFile(d)as z:
    with z.open(z.namelist()[0])as o:
     fields=o.readline().strip().split(b',');assert fields[5]==b'created_time'
     while True:
      b=o.read(4000000)
      if not b:break
      buf=(b+o.readline()).splitlines()
      if int(buf[-1].split(b',')[5])<u-60000 or int(buf[0].split(b',')[5])>=v+60000:continue
      for line in buf:
       r=line.split(b',');tm=int(r[5])
       if not u<=tm<v:continue
       assert r[0].decode()==s+'-USDT-SWAP'and r[2].lower()in [b'buy',b'sell']
       rows.append([tm,int(r[1]),float(r[3]),float(r[4]),1 if r[2].lower()==b'buy'else -1])
   rows.sort(key=lambda x:(x[0],x[1]))
   assert len(set(r[1]for r in rows))==len(rows)
   op=[r[2]for r in rows];bar=[u,op[0],max(op),min(op),op[-1],math.fsum(o[3]for o in rows)]
   match=all(abs(e-j)<1e-6 for e,j in zip(bar,a['bar']))
   print(k,date,len(rows),match, (bar,a['bar'])if not match else '',flush=True)
   allrows[k]=dict(rows=rows,sha=hashlib.sha256(d.read_bytes()).hexdigest(),match=match)
   cache.write_text(json.dumps(allrows[k],separators=(',',':')))
 (p/'backup.json').write_text(json.dumps(allrows,separators=(',',':')))
if __name__=='__main__':harvest()
