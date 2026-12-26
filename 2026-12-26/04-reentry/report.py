from prep import *
import csv,io,json,collections
def rd(p):
 with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(n):return rd('reports/'+n+'.csv')
def put(n,head,data):
 buf=io.StringIO(newline='');w=csv.writer(buf);w.writerow(head.split())
 for row in data:
  assert len(row)==len(head.split()),row
  w.writerow([round(x,7) if isinstance(x,float) else x for x in row])
 store('reports/'+n+'.csv',buf.getvalue().encode('utf-8-sig'))
def sumf(a,k):return sum(float(z[k]) for z in a)
def count(a,k):return sum(float(z[k])>0 for z in a)
groups=['continuous','isolated','fresh'];labels=['连续长段','已知两月','新增检验']
costs=['5_6_1','10_12_1','5_6_3','6_6_1','6_12_1']
gates=table('月度达标');models={z['编号']:z['规则'] for z in gates}
assert len(models)==13 and all(int(z['同时达标月'])==0 for z in gates)
data={};out=[];sc=[];follow=[];cashflows=[];monthly=[];stopstat=[]
for g,label in zip(groups,labels):
 stats=rd('out/'+g+'-stats.csv');days=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 trades=collections.defaultdict(list)
 for z in rd('out/'+g+'-orders.csv'):trades[z['key']].append(z)
 for r in stats:
  if r['id'] not in models:continue
  k=r['key']
  fields='n w wr net end dd low fees slippage gross fund reb60 reb65 active minTake n2 w2 net2 btcN btcNet same streak'.split()
  z={h:round(float(r[h]),6) if r[h] else None for h in fields}
  if r['period']!='all':
   monthly.append([r['period'],r['id'],'_'.join(k.split('_')[-3:]),z]);continue
  balance=100;seq=[100]
  for dt,v in sorted(days[k].items()):
   balance+=v;seq.append(round(balance,4))
  assert abs(balance-z['end'])<.000002
  z.update(curve=seq,dates=[r['from'],r['to']],id=r['id'])
  data[k]=z
 lv=trades[g+'_all_LV_5_6_1'];q=[z for z in lv if z['second']=='1']
 for key,a in [('组合',lv),('缩量二次试探',q),('原波段',[z for z in lv if z['second']=='0'])]:
  gross,fee,slip,fund,net=[sumf(a,i) for i in ['gross','fee','slip','fund','net']]
  assert abs(gross-fee-slip+fund-net)<1e-6
  cashflows.append([label,key,len(a),count(a,'net'),gross,fee,slip,fund,net,net+fee*.60,net+fee*.65,sum(r['why']=='SL' for r in a),sum(r['why']=='TP' for r in a)])
 pairs={(v['s'],v['entryTime']):v for v in q if v['why']=='SL'}
 a=rd('out/'+g+'-after.csv')
 assert len(pairs)==len(a)
 for i in a:
  p=pairs.pop((i['s'],i['entry']))
  assert p['net']==i['original'] and p['exitTime']==i['sl'] and i['exit']>i['sl']
  assert abs(float(i['delta'])+float(i['original'])-float(i['net']))<1e-7
  if i['reason']=='TP':assert float(i['net'])>=float(p['goal'])
  follow.append([label,i['s'],'多' if i['d']=='1' else '空']+[i[k] for k in 'entry sl original edge first exit reason net delta worst best'.split()])
 assert not pairs
 stopstat.append([label,len(a),sum(bool(r['first']) for r in a),sum(r['reason']=='TP' for r in a),count(a,'net'),count(a,'delta'),sumf(a,'original'),sumf(a,'net'),min(float(r['worst']) for r in a)])
put('止损后跟踪','区间 币种 方向 入场 原止损 原净利 原边界 首次回本 其他退出时刻 其他退出条件 单笔重估净利 净利差 最差估值 最好估值',follow)
put('交易成本拆解','区间 LV组成 成交 净胜 价格毛利 交易费 滑点 净资金费 净利 假设返60净利 假设返65净利 硬止损 主动止盈',cashflows)
put('止损后统计','区间 硬止损 后续曾回本 后续主动止盈 后续净盈利 后续改善 原净利合计 其他退出净利合计 最差单笔估值',stopstat)
assert len(monthly)==17*13*2 and len(data)==13*3*5 and len(follow)==25
p=dict(models=models,periods=groups,labels=labels,stats=data,monthly=sorted(monthly),gates=gates,windows=table('15天独立启动'),costs=costs,stops=stopstat,parts=cashflows,drop=table('剔除BTC空单'),filters=table('信号筛选'),details=[r for r in table('二试逐笔') if r['版本']=='LV'])
print('PASS',len(data),'curves',len(monthly),'model-months',len(follow),'stop checks',flush=True)
for z in stopstat:print(*z)
if __name__=='__main__':
 doc=Path('template.html').read_text('utf8')
 assert doc.count('@PAYLOAD@')==1
 doc=doc.replace('@PAYLOAD@',json.dumps(p,ensure_ascii=False,separators=(',',':'),allow_nan=False))
 store('reports/二次试探研究.html',doc.encode())
 print('PASS HTML',len(doc.encode()),sha(doc.encode()))
