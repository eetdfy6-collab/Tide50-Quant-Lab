import json,sys,csv,datetime as dt
from pathlib import Path
from decimal import Decimal as D
study=Path(sys.argv[1])
base=Path(__file__).parent
def t(date):return int(dt.datetime.fromisoformat(date+'T00:00:00+08:00').timestamp()*1000)
H=3600000
rows={};total=0
for s in ['BTC','ETH','BNB','SOL','XRP']:
 data={}
 for month in ('08','09'):
  path=base/f'{s}-USDT-SWAP-fundingrates-2026-{month}.csv'
  with path.open(encoding='utf-8-sig') as fin:
   for r in csv.DictReader(fin):
    ts=int(r['funding_time'])
    assert r['instrument_name']==s+'-USDT-SWAP' and ts not in data
    data[ts]=D(r['funding_rate'])
 ref={int(r['fundingTime']):D(r['realizedRate']) for r in json.loads((study/'data'/f'{s}-f-0.json').read_text(encoding='utf-8'))}
 overlap=set(ref)&set(data)
 print(s,len(data),len(overlap),sum(data[k]!=ref[k] for k in overlap),max(abs(data[k]-ref[k])for k in overlap),min(data),max(data))
 assert len(overlap)>30 and all(data[k]==ref[k] for k in overlap)
 assert set(data)==set(range(t('2026-08-01'),t('2026-10-01'),8*H))
 total+=len(overlap)
 rows[s+'USDT']=[[j,float(data[j])] for j in sorted(data) if t('2026-08-31')<=j<t('2026-09-17')]
print('matched',total)
(base/'early-funding.json').write_text(json.dumps(rows,separators=(',',':')),encoding='utf-8')

