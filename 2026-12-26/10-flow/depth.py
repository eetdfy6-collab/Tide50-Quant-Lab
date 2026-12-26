from common import *
from statistics import median
import math
logs=[json.loads(v) for v in Path('books/records.jsonl').read_text().splitlines()]
rows=[];summary=[]
for s in ['BTC','ETH']:
 samples=[v for v in logs if v['symbol']==s and 'file' in v]
 assert len(samples)>=2 and samples[0]['i']==-1
 data=[]
 for v in samples:
  p=Path('books/raw')/v['file'];assert sha(p.read_bytes())==v['sha']
  a=read(p)['data'][0]
  if v['i']==-1:
   assert a['instId']==s+'-USDT-SWAP' and a['ctValCcy']==s
   step=float(a['lotSz']);ct=float(a['ctVal'])*float(a['ctMult']);assert ct>0
   continue
  t=int(a['ts']);asks,bids=[[(float(z[0]),float(z[1])) for z in a[k]] for k in ['asks','bids']]
  ask,bid=asks[0][0],bids[0][0];mid=(ask+bid)/2
  assert 0<bid<ask and t<=v['end']+3000
  for d,side in [(1,asks),(-1,bids)]:
   assert all(d*(z[0]-y[0])>0 and z[1]>0 for y,z in zip(side,side[1:]))
   best=side[0][0];q=math.floor(500/(best*ct*step))*step
   left=q;amount=0;lev=0
   for price,sz in side:
    done=min(left,sz);left-=done;amount+=done*ct*price;lev+=1
    if left<1e-7:break
   assert left<1e-7 and q>0
   avg=amount/(q*ct)
   row=[s,v['i'],t,cn(t),'买' if d>0 else '卖',ask,bid,mid,q,amount,lev,(ask-bid)*1e4/mid,d*(avg-mid)*1e4/mid,max(0,d*(avg-best)*1e4/best),side[0][1]*ct*best,v['end']-v['start'],v['end']-t]
   rows.append(row);data.append(row)
 for name in ['买','卖']:
  a=[v for v in data if v[4]==name]
  distinct=len(set(v[2] for v in a))
  def md(i):return median(v[i] for v in a)
  info=[s,name,len(a),distinct,a[0][3],a[-1][3],md(9),md(11),md(12),max(v[12] for v in a),sum(v[10]>1 for v in a),max(v[13] for v in a),min(v[14] for v in a),md(15),md(16)]
  summary.append(info);print(*[round(v,5) if isinstance(v,float) else v for v in info])
table('盘口逐次','币种 序号 毫秒 北京时间 方向 卖一 买一 中点 张数 金额 档数 全点差BP 中点成本BP 深度成本BP 一档金额 请求耗时毫秒 收到时距快照毫秒',rows)
table('盘口摘要','币种 方向 样本 独立时戳 首条 末条 名义金额中位 全点差中位BP 中点成本中位BP 中点最差BP 跨档次数 最差深度成本BP 一档最小金额 请求耗时中位毫秒 收到时距快照中位毫秒',summary)
print('PASS books',len(rows),'sides')
