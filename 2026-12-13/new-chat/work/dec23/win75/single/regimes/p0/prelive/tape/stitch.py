from fetch_dec import *
for s in S:
 rows=[]
 for f in sorted(Path.cwd().glob(f'{s}-USDT-SWAP-candlesticks-*.csv')):
  with f.open(encoding='utf-8-sig',newline='') as g:
   reader=csv.reader(g)
   header=next(reader)
   assert header[8]=='open_time' and header[5]=='vol',header
   for row in reader:
    assert row[0]==s+'-USDT-SWAP' and row[9]=='1'
    rows.append([int(row[8]),*map(float,row[1:6])])
 for f in sorted(Path.cwd().glob(f'{s}-tail-*.json')):
  for row in json.loads(f.read_bytes()):
   assert row[-1]=='1'
   rows.append([int(row[0]),*map(float,row[1:6])])
 rows.sort()
 assert len(rows)==(hi-lo)//M,len(rows)
 for j,(t,o,h,l,c,v) in enumerate(rows):
  assert t==lo+j*M and 0<l<=min(o,c)<=max(o,c)<=h and v>=0,(j,t,o,h,l,c,v)
 dest=Path(s+'.json')
 dest.write_text(json.dumps(rows,separators=(',',':')),encoding='utf8')
 print(s,len(rows),rows[0],rows[-1],flush=True)
