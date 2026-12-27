from pathlib import Path
import difflib,sys
p=Path('guard/nov/verify.py')
a=p.read_text('utf8')
b=a.replace('2022-11-06T00:00','2026-12-26T20:00').replace('2023-01-05T00:00','2026-12-27T18:00').replace('START=BEGIN-8*60*M','START=BEGIN-20*60*M').replace('import email.utils as eu, archives','import email.utils as eu').replace('[(START,BEGIN+30*DAY),(BEGIN+30*DAY,END)]','[(START,END)]').replace('for j in range(8):','for j in range(20):').replace('h=warm[-8+j]','h=warm[-20+j]')
b=b[:b.index('for sym,rs in archives.rows()')]+'''for s in S:
 f=RAW/(s+'-rates.json')
 if not f.exists():
  ck('--verify' not in sys.argv,'fund cache')
  req=uw.Request('https://www.okx.com/api/v5/public/funding-rate-history?instId='+s+'-USDT-SWAP&limit=20',headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
  with uw.urlopen(req,timeout=10) as rep:store(f,rep.read())
 raw=json.loads(f.read_bytes())
 ck(raw['code']=='0' and all(r['instId']==s+'-USDT-SWAP' for r in raw['data']),'rate symbol')
 allrows[s]['f']=raw['data']
'''+b[b.index('with ThreadPoolExecutor'):]
b=b.replace(' if len(valid)<5:print',' if len(valid)<5:print').replace(' z=dict(start=START',' ck(all(float(row[5])>0 for row in a["d"]), "zero volume")\n z=dict(start=START')
for f,c in [('next.py',b),('next.py.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),str(p),'peer/next.py')))]:
 q=Path('peer',f)
 if '--write' in sys.argv:q.write_bytes(c.encode())
 assert q.read_bytes()==c.encode()
