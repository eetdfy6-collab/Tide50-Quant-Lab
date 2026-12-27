from stats import *
import json,datetime as dt
z=json.loads((root/'jan/BTC.json').read_bytes())
time=lambda i:dt.datetime.fromtimestamp((z['start']+60000*i)/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
idx=lambda s:(int(dt.datetime.fromisoformat(s+'+08:00').timestamp()*1000)-z['start'])//60000
p=next(r for r in en if r['n']=='V' and r['setup']=='2023-01-14 06:40')
q=next(r for r in en if r['n']=='V2' and r['setup']==p['setup'])
assert p['entry']==q['entry'] and p['why']=='主动止盈' and q['why']=='止损'
rows=[]
for i in range(idx(p['entry']),idx(p['exit'])+1):
 m=z['m'][i];tick=z['deals'][i]
 row=dict(t=time(i),mark=m[0],low=m[2],high=m[1],trade=tick[0],baseStop=p['stop'],doubleStop=q['stop'],take=p['take'])
 rows.append(row)
baseLo=min(r['low'] for r in rows if r['t']<q['exit'])
worst=min(baseLo,rows[idx(q['exit'])-idx(q['entry'])]['mark'])
assert p['stop']<worst<=q['stop']
print('PASS counterexample',p['stop'],worst,q['stop'],p['net'],q['net'])
save('成本反转分钟路径',rows)
