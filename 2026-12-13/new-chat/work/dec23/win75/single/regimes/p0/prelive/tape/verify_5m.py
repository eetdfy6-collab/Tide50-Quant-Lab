import sys, json
from pathlib import Path
from decimal import Decimal as D
study=Path(sys.argv[1])
for s in ['BTC','ETH','SOL','XRP','BNB']:
 one=json.loads(Path(s+'.json').read_bytes(),parse_float=D)
 five={}
 for f in [study/'bulk'/(s+'USDT-v.json'),Path('../../data')/(s+'-v.json'),Path('../../../data')/(s+'-v.json')]:
  for row in json.loads(f.read_bytes(),parse_float=D):five[int(row[0])]=row[1:6]
 mismatch=[];missing=[]
 for i in range(0,len(one),5):
  a=one[i:i+5];t=a[0][0]
  b=[next((r[1] for r in a if r[5]),a[0][1]),max(z[2] for z in a),min(z[3] for z in a),a[-1][4],sum(z[5] for z in a)]
  if t not in five:missing.append(t)
  elif b!=five[t]:mismatch.append((t,b,five[t]))
 print(s,len(one)//5,len(mismatch),mismatch[:1],len(missing),missing[:1],sum(1 for z in one if z[5]==0))
 assert not mismatch and not missing
