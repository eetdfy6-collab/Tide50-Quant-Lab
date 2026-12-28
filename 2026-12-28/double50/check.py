from pathlib import Path
import sys,json,csv,statistics as st,collections as co
p=Path(__file__).resolve().parent
labels={'guard':'原版 LGguard','impulse':'增加双币同涨时的强势突破多单','recross':'增加上行时重返均线的多单','restore':'增加跌破两小时低点后收回的多单','three':'合并三类多单','bothways':'三类多单加 ETH 同跌破位空单','sync':'双币同步时增加一小时突破交易'}
def loadall(d,fs):
 data=[json.loads((d/(f+'.json')).read_bytes()) for f in fs]
 return {t['id']:t for a in data for t in a['accounts']if t['g']=='month'},[t for a in data for t in a['trades']if t['g']=='month']
def evaluate(src,out,files):
 aa,tt=loadall(p,files);a0,t0=loadall(src,files)
 month=co.defaultdict(list);tref=co.defaultdict(list)
 for r in tt:month[r['id']].append(r)
 for t in t0:tref[t['id']].append(t)
 for i,a in aa.items():
  tr=month[i];d=2 if a['n'].endswith('2')else 1
  assert len(tr)==a['count']and a['win']==sum(t['net']>0 for t in tr)
  assert abs(sum(t['net']for t in tr)+50-a['eq'])<1e-6
  if a['n']in('LGguard','LGguard2'):
   assert abs(a0[i]['eq']-a['eq'])<1e-7 and abs(a0[i]['dd']-a['dd'])<1e-7
   assert tr==tref[i]
  for t in tr:
   q=t['q'];s=t['d'];x=t['entryPrice'];y=t['exitPrice']
   assert a['start']<t['signal']<t['entry']<t['exit']<=a['end']
   assert q*s>0 and t['margin']<=.05*t['eq']+1e-7 and abs(t['margin']*100-abs(q)*x)<1e-6
   assert abs(t['net']-q*(y-x)+t['fee']-t['fund'])<1e-6
   assert abs(t['fee']-abs(q)*(x+y)*d*.0005)<1e-6
   assert abs(t['entryRaw']*(1+s*.0006*d)-x)<1e-6 and abs(t['exitRaw']*(1-s*.0006*d)-y)<1e-6
   if t['why']=='主动止盈':assert t['net']>=max(4,.8*t['margin'])-1e-7
 stats=[];rows=[];winmonths=[]
 for k,v in labels.items():
  for cost in [1,2]:
   z=sorted((a for a in aa.values()if a['n']=='LG'+k+('2'if cost==2 else'')),key=lambda x:x['start'])
   assert len(z)==len(aa)//14
   nets=[r['net'] for r in z];num=sum(r['count']for r in z);win=sum(r['win']for r in z);top=max(z,key=lambda j:j['eq']);bottom=min(z,key=lambda j:j['eq'])
   stat=[v,cost,len(z),num,win,100*win/num,num/len(z),sum(nets)/num,st.mean(nets),st.median(nets),sum(r['eq']>=100 for r in z),sum(r['eq']<50 for r in z),sum(r['count']==0 for r in z),sum(r['count']>=40 for r in z),sum(r['eq']>=100 and r['count']>=40 and 4*r['win']>=3*r['count'] for r in z),top['start'][:7],top['eq'],bottom['start'][:7],bottom['eq'],min(r['low']for r in z),max(r['dd']for r in z),sum(r['eq']>=100 for r in z if r['start']>='2025-01-01')]
   stats.append(stat)
   print(k,cost,' '.join(str(round(t,2))if isinstance(t,float)else str(t)for t in stat[3:]))
   for a in z:
    w=a['win']/a['count']*100 if a['count'] else ''
    rows.append([v,cost,a['start'][:7],50,a['count'],a['win'],w,a['net'],a['eq'],a['dd'],a['low'],a['fee'],a['slip'],a['fund'],int(a['eq']>=100)])
    if a['eq']>=100:winmonths.append((k,cost,a['start'][:7],round(a['eq'],2),a['count'],a['win']))
 print(len(aa),len(tt),'doubles',winmonths)
 if len(files)==3:
  def save(f,head,records):
   with (out/f).open('w',encoding='utf-8-sig',newline='')as h:
    w=csv.writer(h);w.writerow(head.split());w.writerows([[round(y,5)if isinstance(y,float)else y for y in line]for line in records])
   assert len(list(csv.reader((out/f).open(encoding='utf-8-sig'))))==len(records)+1
  out.mkdir(exist_ok=True,parents=True)
  save('50U翻倍测试-7版汇总.csv','机制 成本倍数 月数 总开仓 净盈利笔数 净胜率% 月均开仓 每笔均盈亏U 月均净收益U 月中位净收益U 月末翻倍月数 亏损月数 零交易月数 交易达40笔月数 翻倍且40笔且75%月数 最好月份 最好月末U 最差月份 最差月末U 最低权益U 月内最大回撤% 近23个月翻倍月数',stats)
  save('50U翻倍测试-分月明细.csv','机制 成本倍数 月份 月初本金U 开仓数 净赢笔数 净胜率% 净盈亏U 期末权益U 最大回撤% 最低权益U 手续费U 估算滑点U 资金费净收支U 月末翻倍',rows)
if __name__=='__main__':evaluate(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:] or ['y23','y24','month'])
