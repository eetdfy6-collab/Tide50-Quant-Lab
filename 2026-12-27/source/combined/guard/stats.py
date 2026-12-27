from pathlib import Path
import csv,io,statistics as st,sys,collections,random
root=Path('guard')
def get(x):
 if x in ('True','False'):return x=='True'
 if not x:return None
 try:return float(x)
 except ValueError:return x
def read(k):
 with (root/(k+'.csv')).open(encoding='utf-8-sig',newline='') as f:return [{k:get(v) for k,v in r.items()} for r in csv.DictReader(f)]
def save(k,rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
 p=root/(k+'.csv');b=s.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:p.write_bytes(b)
 assert p.read_bytes()==b
def group(r):return {'month':'主样本','winter':'补充短段','recent':'最近25天'}.get(r['g'],r['start'][:4])
def which(n):
 return 'V' if n.islower() or n in 'UT' else 'D' if n in 'DEVZFLA' else 'E'
def sm(a,k='net'):return sum(r[k] for r in a)
def win(a):return sum(r['net']>0 for r in a)
def pc(a,b):return a*100/b if b else None
def iid(y):
 if len(y)<12:return None,None
 s=random.Random(1227);n=len(y)
 z=sorted(sum(s.choices(y,k=n))/n for j in range(5000))
 return z[124],z[4874]
def key(i):return i['start'],i['s'],i['d'],i['type'],i['signal'],i['setup']
def ix(rows,k):
 z={k(i):i for i in rows};assert len(z)==len(rows)
 return z
ac=read('逐期账户')+read('追加账户')
tr=read('完整逐单')+read('追加逐单')
events=read('候选')
codes='DVEskcpgbSKCPGBUZFLAT'
groups=['主样本','2025','2026','2023','2024','最近25天','补充短段']
labels={'D':'不加 BTC 二试','V':'量价二试','E':'全部二试','s':'V 结构低点','k':'V 收盘锚定','c':'V 只收紧','p':'V 两次达标','g':'V 达标后回吐','b':'V 低点＋回吐','S':'E 结构低点','K':'E 收盘锚定','C':'E 只收紧','P':'E 两次达标','G':'E 达标后回吐','B':'E 低点＋回吐','U':'V 全户回吐','Z':'D 全户回吐','F':'D 跳过 ETH 快多','L':'D 跳过 ETH 普通突破多','A':'D 跳过 ETH 两类突破多','T':'V 跳过 ETH 两类突破多'}
def bins(rows):
 z=collections.defaultdict(list)
 for i in rows:
  z[group(i),i['n']].append(i)
  if i['g']=='month':z[i['start'][:4],i['n']].append(i)
 return z
A=bins(ac);R=bins(tr)
summ={};attr={};paired=[];longs=[];bytype=[]
for g in groups:
 for n in codes:
  for suffix in ('','2'):
   m=n+suffix;base=which(n)+suffix
   a=A[g,m];b=R[g,m];p=[r for r in b if r['type']=='tap']
   orig={i['start']:i['eq'] for i in A[g,base]};plain={i['start']:i['eq'] for i in A[g,'D'+suffix]}
   diff=[i['eq']-orig[i['start']] for i in a]
   lo,hi=iid(diff)
   assert abs(sm(b)-(sm(a,'eq')-100*len(a)))<1.e-6
   zz=dict(组=g,代号=m,方案=labels[n],对照=base,期数=len(a),正收益期=sum(i['eq']>100 for i in a),均末=st.mean(i['eq'] for i in a),中位末=st.median(i['eq'] for i in a),最低末=min(i['eq'] for i in a),最差回撤=max(i['dd'] for i in a),均回撤=st.mean(i['dd'] for i in a),最低权益=min(i['low'] for i in a),每期单=len(b)/len(a),最多单=max(i['count'] for i in a),总单=len(b),赢=win(b),净胜率=pc(win(b),len(b)),满40=sum(i['count']>=40 for i in a),满75=sum(i['count']>0 and i['win']>=.75*i['count'] for i in a),总净=sm(b),毛=sm(b,'gross'),手续费=sm(b,'fee'),滑点=sm(b,'slip'),资金费=sm(b,'fund'),事后返65均末=st.mean(i['reb'] for i in a),二试数=len(p),二试胜=win(p),二试净=sm(p),曾达标=sum(i['ever'] for i in p),达标后亏=sum(i['ever'] and i['net']<0 for i in p),提前=sum(i['why']=='提前止盈' for i in b),持仓占比=pc(sm(a,'held'),sm(a,'samples')),双仓占比=pc(sm(a,'dual'),sm(a,'samples')),较D=st.mean(i['eq']-plain[i['start']] for i in a),配对差=st.mean(diff),改善期=sum(v>1e-6 for v in diff),变差期=sum(v< -1e-6 for v in diff),去最好一期=(sum(diff)-max(diff))/(len(diff)-1) if len(diff)>1 else None,差下界=lo,差上界=hi)
   summ[g,m]=zz
   if g not in ('2025','2026'):
    by=collections.defaultdict(list)
    for i in b:by[(i['s'],i['d'],i['type'])].append(i)
    for (s,d,k),z in by.items():
     bytype.append(dict(组=g,代号=m,币=s,方向='多' if d>0 else '空',信号=k,数=len(z),盈利=win(z),毛=sm(z,'gross'),手续费=sm(z,'fee'),滑点=sm(z,'slip'),资金费=sm(z,'fund'),净=sm(z),触标=sum(i['ever'] for i in z),亏损且曾达标=sum(i['ever'] and i['net']<0 for i in z)))
   if n=='D' or g in ('2025','2026'):continue
   left=ix(R[g,base],key);right=ix(b,key)
   rows=[]
   for k in sorted(set(left)|set(right)):
    x,y=left.get(k),right.get(k);r=x or y
    u=x['net'] if x else 0;v=y['net'] if y else 0
    reason='新增' if not x else '消失' if not y else '入场时间变' if x['entry']!=y['entry'] else '退出时间变' if x['exit']!=y['exit'] else '同进同出'
    size=y['q']/x['q'] if x and y else None
    fixed=(v/size-u) if size else None
    arow=dict(组=g,代号=m,对照=base,信号=r['signal'],币=r['s'],方向='多' if r['d']==1 else '空',类型=r['type'],差别=reason,原净=x and u,新净=y and v,实差=v-u,原数量折算差=fixed,原出=x and x['exit'],新出=y and y['exit'],原因=x and x['why'],新因=y and y['why'],原入=x and x['entry'],新入=y and y['entry'],原止损=x and x['stop'],新止损=y and y['stop'])
    if reason!='同进同出' or abs(v-u)>1e-7:paired.append(arow)
    rows.append(arow)
   assert abs(sm(rows,'实差')-sum(diff))<1e-6
   p=[r for r in rows if r['类型']=='tap' and r['原净']!=None and r['新净']!=None]
   same=[r for r in rows if r['差别']=='退出时间变']
   attr[g,m]=dict(组=g,代号=m,配对二试=len(p),胜转负=sum(r['原净']>0>r['新净'] for r in p),负转胜=sum(r['原净']<0<r['新净'] for r in p),不同退出=len(same),改出场多赚=sum(max(0,r['实差']) for r in same),改出场少赚=sum(min(0,r['实差']) for r in same),改出场合计=sm(same,'实差'),同量改出场=sm(same,'原数量折算差'),新增=sum(r['差别']=='新增' for r in rows),新增影响=sum(r['实差'] for r in rows if r['差别']=='新增'),消失影响=sum(r['实差'] for r in rows if r['差别']=='消失'),同进出仓位变化=sum(r['实差'] for r in rows if r['差别']=='同进同出'),入场变动=sum(r['实差'] for r in rows if r['差别']=='入场时间变'),总差=sum(diff))
lookup={n:ix(R['主样本',n],key) for n in 'Vskpgb'}
for k,i in sorted(lookup['V'].items()):
 if i['type']!='tap':continue
 r=dict(入场=i['entry'],平仓=i['exit'],退出=i['why'],毛=i['gross'],手续费=i['fee'],滑点=i['slip'],资金费=i['fund'],净额=i['net'],门槛=i['goal'],最高净=i['peak'],最高时间=i['atPeak'],结论='达到门槛后转亏' if i['net']<0 and i['ever'] else '未达门槛且亏损' if i['net']<0 else '盈利',原止损=i['stop'],低点止损=i['structure'])
 for n in 'skpgb':r[labels[n]]=lookup[n].get(k,{}).get('net')
 longs.append(r)
for name,rows in [('方案汇总',list(summ.values())),('同信号归因',paired),('归因汇总',list(attr.values())),('分币损益',bytype),('三十一笔复核',longs)]:save(name,rows)
if __name__=='__main__':
 for n in codes:
  print(n,*[round(summ[g,n]['均末'],2) for g in groups],*[round(summ['主样本',n][k],2) for k in ['配对差','去最好一期','差下界','差上界','净胜率','最多单','最差回撤']],round(summ['主样本',n+'2']['均末'],2))
 for n in 'skgUZ':print(attr['主样本',n])
 print('PASS grouped',len(ac),len(tr),len(summ),len(paired))
