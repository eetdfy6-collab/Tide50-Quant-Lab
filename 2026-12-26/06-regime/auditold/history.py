"""Offline attribution of existing W/PW ledgers. Python 3.11+, stdlib only."""
import argparse, collections, csv, datetime as dt, hashlib, io, json, statistics
from pathlib import Path
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('source',nargs='?',type=Path,default=root/'../prior/out')
arg.add_argument('--save',action='store_true',help='Only create missing output files')
opts=arg.parse_args()
hashes={'joined-orders.csv':'525a5bcf864f69515d554d2a45324302a15ac16f1b562fd776ae0cc4e1258f66','joined-stats.csv':'184e75d87d24f58a0fe0cc081a74ffeb01e00190a5a23f6e466d588dae8e3ca7','joined-daily.json':'18ac0853ac4e8a03785ef02c25d776af3052ed9a29afd2c21fab7b6e1cedd519'}
def source(n):
 b=(opts.source/n).read_bytes()
 assert hashlib.sha256(b).hexdigest()==hashes[n],n
 return b.decode('utf-8-sig')
def read(n):
 return csv.DictReader(io.StringIO(source(n),newline=''))
def write(n,title,a):
 buf=io.StringIO(newline='');writer=csv.writer(buf);head=title.split()
 writer.writerow(head)
 for row in a:
  assert len(row)==len(head),(row,head)
  writer.writerow([round(v,7) if isinstance(v,float) else v for v in row])
 b=buf.getvalue().encode('utf-8-sig')
 path=root/(n+'.csv')
 if opts.save and not path.exists():path.write_bytes(b)
 assert path.read_bytes()==b,n
 print('PASS',n,len(a),len(b),hashlib.sha256(b).hexdigest()[:16])
def close(x,y): assert abs(x-y)<1e-5,(x,y)
def total(a,field='net'):return sum(float(v[field]) for v in a)
def share(a):
 return [len(a),sum(r['net']>0 for r in a),sum(r['reason']=='SL' for r in a),total(a),total(a,'raw'),total(a,'fee'),total(a,'slip'),total(a,'fund'),statistics.mean(r['net']/r['N']*1e4 for r in a) if a else '']
def sections(a,flag):
 result=[];begin=None
 for i,v in enumerate(a):
  if flag(v):
   if begin is None:begin=i
  elif begin is not None:
   result.append((begin,i));begin=None
 if begin is not None:result.append((begin,len(a)))
 return result
modes={'base':'基准','double':'双倍'}
stats={r['key']:r for r in read('joined-stats.csv') if r['n'] in ['W','PW'] and r['mode'] in modes and r['period']=='all'}
assert len(stats)==4
book=collections.defaultdict(list)
for r in read('joined-orders.csv'):
 if r['key'] not in stats:continue
 for k in ['N','net','raw','fee','slip','fund']:r[k]=float(r[k])
 close(r['net'],r['raw']-r['fee']-r['slip']+r['fund'])
 book[r['key']].append(r)
daily=json.loads(source('joined-daily.json'))
hist={};summary=[];bydir=[];under=[];runs=[];comp=[];tally=[];monthly=[];pairs=[];days=602
for k,z in stats.items():
 model=z['n'];cost=modes[z['mode']]
 src=book[k];assert len(src)==int(z['trades']) and sum(r['net']>0 for r in src)==int(z['wins'])
 assert all(int(src[j-1]['out'])<=int(src[j]['out']) for j in range(1,len(src)))
 close(total(src),float(z['net']))
 h=sorted(daily[k].items());assert len(h)==days
 ts=[dt.date.fromisoformat(t) for t,v in h]
 assert all(t==ts[0]+dt.timedelta(days=i) for i,t in enumerate(ts))
 eq=[100.]
 for t,v in h:eq.append(eq[-1]+v)
 close(eq[-1],float(z['end']))
 hist[model,cost]=eq
 top=total(sorted(src,key=lambda r:r['net'],reverse=True)[:5])
 slices=sections(eq[1:],lambda x:x<100-1.e-7)
 for i,j in slices:
  low=min(eq[i+1:j+1]);pos=eq.index(low,i+1,j+1)
  under.append([model,cost,ts[i],ts[j-1],j-i,low,ts[pos-1],ts[j] if j<days else '期末未回本',eq[j+1] if j<days else ''])
 sl=sections(src,lambda r:r['net']<0)
 for i,j in sl:
  q=src[i:j]
  runs.append([model,cost,src[i]['closed'],src[j-1]['closed'],j-i,total(q),','.join(v['s'][:3]+('多' if v['d']=='1' else '空') for v in q)])
 assert max(j-i for i,j in sl)==int(z['streak'])
 months=collections.defaultdict(list)
 for i,t in enumerate(ts):months[t.isoformat()[:7]].append(i)
 ym=[]
 for mo,ii in months.items():
  v=eq[ii[-1]+1]-eq[ii[0]];ym.append(v)
  monthly.append([model,cost,mo,int(len(ii)==(dt.date(ts[ii[-1]].year+int(ts[ii[-1]].month==12),1+ts[ii[-1]].month%12,1)-ts[ii[0]]).days and ts[ii[0]].day==1),eq[ii[0]],eq[ii[-1]+1],v,v/eq[ii[0]]*100,len([r for r in src if r['opened'].startswith(mo)])])
 ml=sections(ym,lambda v:v<-.0000001)
 i,j=max(ml,key=lambda t:t[1]-t[0])
 i0,j0=max(slices,key=lambda t:t[1]-t[0])
 summary.append([model,cost,len(src),total(src),top,total(src)-top,eq[-1],sum(b-a for a,b in slices),ts[i0],ts[j0-1],j0-i0,ts[j0] if j0<days else '期末未回本',min(eq[1:]),ts[eq.index(min(eq[1:]))-1],float(z['low']),float(z['dd']),int(z['streak']),list(months)[i],list(months)[j-1],j-i,sum(ym[i:j]),ym[-1]])
 for year in ['全部','2025','2026','2026-12']:
  rs=[r for r in src if year=='全部' or r['closed'].startswith(year)]
  bydir.append([model,cost,year,'总体','全部']+share(rs))
  for s in ['BTC','ETH']:
   for d in ['1','-1']:
    batch=[r for r in rs if r['s'].startswith(s) and r['d']==d]
    bydir.append([model,cost,year,'品种方向',s+('多' if d=='1' else '空')]+share(batch))
  for kind in ['wait','breakout','retest','fast','pullback']:
   bydir.append([model,cost,year,'信号类型',kind]+share([r for r in rs if r['kind']==kind]))
for m,cost in modes.items():
 w=hist['W',cost];p=hist['PW',cost]
 for length,stride,mode in [(30,1,'30日滚动'),(30,30,'30日无重叠'),(90,90,'90日无重叠')]:
  windows=[]
  for a in range(0,days-length,stride):
   b=a+length
   wr=(w[b]/w[a]-1)*100;pr=(p[b]/p[a]-1)*100
   diff=pr-wr
   windows.append((wr,pr,diff))
   comp.append([cost,mode,ts[a],ts[b-1],w[a],w[b],wr,p[a],p[b],pr,diff])
  tally.append([cost,mode,len(windows),sum(d>1.e-6 for _,_,d in windows),sum(abs(d)<=1.e-6 for _,_,d in windows),sum(d< -1.e-6 for _,_,d in windows),sum(x>1e-6 for x,_,_ in windows),sum(y>1e-6 for _,y,_ in windows),sum(x< -1.e-6 and y< -1.e-6 for x,y,_ in windows),*[statistics.median(v[i] for v in windows) for i in range(3)]])
 def index(n):
  s=book['joined_all_'+n+'_'+m]
  idx={(r['origin'],r['kind'],r['d'],r['s']):r for r in s};assert len(idx)==len(s)
  return idx
 a=index('W');b=index('PW')
 for typ,keys in [('共同',a.keys()&b.keys()),('仅W',a.keys()-b.keys()),('仅PW',b.keys()-a.keys())]:
  for kind,flag in [('全部',lambda r:True),('BTC等反弹空单',lambda r:r[1]=='wait'),('普通单',lambda r:r[1]!='wait')]:
   keys1=sorted(k for k in keys if flag(k))
   left=[a[k] for k in keys1 if k in a];right=[b[k] for k in keys1 if k in b]
   pairs.append([cost,typ,kind,len(keys1),total(left),total(right),total(right)-total(left),share(left)[-1],share(right)[-1]])
write('旧版资金复盘','方案 成本 笔数 净利 前五净利 余下净利 期末权益 低于本金日数 最长低于本金起日 末日 日数 恢复日 日末最低 日末最低日期 分钟采样最低 最大回撤百分比 最长连亏单 最长连亏月起 末 月数 合计权益变化 最后不足整月权益变化',summary)
write('旧版分项归因','方案 成本 平仓期 分类 分组 笔数 净胜 硬止损 净利 毛利 手续费 滑点 净资金费 单笔净收益基点均值',bydir)
write('旧版本金恢复','方案 成本 低于本金开始 低于本金最后 日数 最低日末权益 最低日 回本日 回本日权益',under)
write('旧版连亏记录','方案 成本 起始平仓 最后平仓 连亏数 合计净利 币向',runs)
write('旧版自然月变化','方案 成本 月份 是否整月 期初 期末 权益变化 变化百分比 入场笔数',monthly)
write('旧版同窗比较','成本 口径 期初日 末日 W起点 W期末 W收益率百分比 PW起点 PW期末 PW收益率百分比 PW减W百分点',comp)
write('旧版同窗统计','成本 口径 窗口数 PW胜W 持平 PW负W W正收益 PW正收益 两者俱亏 W中位百分比 PW中位百分比 差值中位百分点',tally)
write('旧版信号归属','成本 归属 组别 信号数 W净利 PW净利 差额 W单笔净收益基点均值 PW单笔净收益基点均值',pairs)
for r in summary+tally+pairs:
 if '基准' in r:print(*r)
