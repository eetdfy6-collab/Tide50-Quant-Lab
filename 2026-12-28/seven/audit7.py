from exp import *
import statistics as st,collections as co,csv,datetime as dt
def write(label,rows):
 with (root/(label+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader()
  for row in rows:w.writerow({k:round(v,7) if type(v)==float else v for k,v in row.items()})
def near(x,y):assert abs(x-y)<1e-6,(x,y)
aa={};tt={};compared=0;output=[]
def read(f):return json.loads(f.read_bytes())
for tag in ['y23','y24','month','carry','dec']:
 d=read(root/(tag+'.json'));ind=co.defaultdict(list)
 for t in d['trades']:ind[t['id']].append(t)
 if tag in ['month','y23','y24']:
  ref=root/'ref'/(tag+'.json')
  if ref.exists():z=read(ref)
  else:
   orig=read(src/('risk'+tag+'.json'))
   z={k:[a for a in orig[k]if a['n'][2:].rstrip('23')in ('guard','triple')]for k in ['trades','accounts']}
   ref.parent.mkdir(exist_ok=True);ref.write_text(json.dumps(z,ensure_ascii=False,separators=(',',':')),'utf8')
  for a in z['accounts']:
   assert a==next(r for r in d['accounts']if r['id']==a['id'])
   assert ind[a['id']]==[q for q in z['trades']if q['id']==a['id']]
   compared+=1
 for a in d['accounts']:
  m=a['start'][:7]if tag!='carry'else '连续';k=a['n'][2:].rstrip('23');c=int(a['n'][-1])if a['n'][-1]in '23'else 1
  key=(m,k,c);assert key not in aa and k in modes;aa[key]=a
  tr=tt[key]=ind[a['id']]
  assert a['count']==len(tr)and a['win']==sum(t['net']>0 for t in tr)
  near(sum(t['net']for t in tr)+50,a['eq'])
  for col in ['fee','fund','slip','net']:near(sum(t[col]for t in tr),a[col])
  opened=[]
  for t in sorted(tr,key=lambda t:t['seq']):
   assert a['start']<t['signal']<t['entry']<t['exit']<=a['end']
   if k in ['lagwide','lagbase']:assert (dt.datetime.fromisoformat(t['entry'])-dt.datetime.fromisoformat(t['signal'])).total_seconds()>=120
   opened=[v for v in opened if v['exit']>t['entry']]
   assert len(opened)<2 and not any(v['s']==t['s']for v in opened)
   opened.append(t)
   q=t['q'];u=t['entryPrice'];v=t['exitPrice'];di=t['d']
   assert q*di>0 and 0<t['margin']<=.05*t['eq']+1e-7
   near(abs(q)*u,100*t['margin']);near(t['goal'],max(4,.8*t['margin']))
   near(t['entryRaw']*(1+di*.0006*c),u);near(t['exitRaw']*(1-di*.0006*c),v)
   near(abs(q)*(u+v)*c*.0005,t['fee']);near(q*(v-u)-t['fee']+t['fund'],t['net'])
   near(t['gross']-t['fee']-t['slip']+t['fund'],t['net'])
   if c>1:assert t['fund']<=0
   if t['why']=='主动止盈':assert t['net']>=t['goal']-1e-7
   if tag=='dec':
    t0=dt.datetime(2022,10,30)
    coin=t['s'][:3]
    if coin not in globals():globals()[coin]=read(root/('dec'+coin+'.json'))
    bars=globals()[coin];ii=lambda s:int((dt.datetime.fromisoformat(s)-t0).total_seconds()/60);i,j=ii(t['entry']),ii(t['exit'])
    near(t['entryRaw'],bars['d'][i][0]);near(t['exitRaw'],bars['d'][j][0]if j<len(bars['d'])else bars['d'][j-1][3])
    assert bars['d'][i][4]>0 and bars['d'][j if j<len(bars['d'])else -1][4]>0
   if k in ['guard','triple','bank','breadth','lagbase','lagwide']and tag!='carry'and c==1:
    output.append(dict(方案=modes[k],时间=m,币=t['s'],方向='多'if q>0 else '空',信号=t['signal'],进入=t['entry'],离场=t['exit'],开仓价=u,退出价=v,净盈亏U=t['net'],费滑U=t['fee']+t['slip'],资金费收支U=t['fund'],出场原因=t['why']))
ms=sorted(set(m for m,k,c in aa if m not in ['连续','2022-12']))
assert len(ms)==45 and len(aa)==47*3*13 and compared==270
print('PASS',len(aa),sum(map(len,tt.values())),compared)
def code(m):return int(m[:4])*12+int(m[-2:])
def fmt(x):return round(x,3)
def total(a):return sum(t['net']for t in a)
def stats(sel):
 a=[aa[i]for i in sel];t=[t for i in sel for t in tt[i]]
 months=[i[0]for i in sel];p=[z['net']for z in a];n=len(a);g=len(t)
 longs=[r for r in t if r['d']==1]
 best=sorted((z['net']for z in t),reverse=True)
 quarters=[sum(p[i:i+3])for i in range(n-2)if code(months[i+2])-code(months[i])==2]
 return dict(月数=n,笔数=g,月均笔数=g/n,净胜率=sum(t['net']>0 for t in t)*100/g if g else None,月均净额=st.mean(p),月中位=st.median(p),净额合计=sum(p),亏损月=sum(z<0 for z in p),最好月末=max(p)+50,最差月末=min(p)+50,最大回撤=max(z['dd']for z in a),最低权益=min(z['low']for z in a),持仓占比=100*sum(z['held']for z in a)/sum(z['samples']for z in a),多笔数=len(longs),多净额=total(longs),多毛额=sum(r['gross']for r in longs),多费滑=sum(r['fee']+r['slip']for r in longs),空笔数=g-len(longs),空净额=total(t)-total(longs),至少40笔月=sum(z['count']>=40 for z in a),翻倍月=sum(z['eq']>=100 for z in a),三项均达标=sum(z['eq']>=100 and z['count']>=40 and 4*z['win']>=3*z['count'] for z in a),去最佳五笔后净额=sum(p)-sum(best[:5]),去最佳十笔后净额=sum(p)-sum(best[:10]),剔除最佳连续三月后月均=(sum(p)-max(quarters))/(n-3)if n>3 else None)
walk=[];choose={}
for i in range(22,len(ms)):
 m=ms[i];train=ms[i-12:i]
 assert [code(j)for j in train]==list(range(code(m)-12,code(m)))
 def score(k,c):return sum(aa[u,k,c]['net']for u in train)
 def loss(k,c):return sum(aa[u,k,c]['net']<0 for u in train)
 eligible=[k for k in modes if not k.startswith('lag') and all(score(k,c)>score('triple',c)+1e-6 and loss(k,c)<=loss('triple',c)for c in (1,2))]
 k=max(eligible,key=lambda z:score(z,2),default='triple');choose[m]=k
 row=dict(训练首月=train[0],训练尾月=train[-1],检验月份=m,选中=modes[k],满足条件数=len(eligible))
 for c in [1,2,3]:
  row[f'{c}档净额']=aa[m,k,c]['net'];row[f'{c}档相对固定3R']=aa[m,k,c]['net']-aa[m,'triple',c]['net']
 walk.append(row)
summary=[];carry=[];detail=[];segments=[];compare=[]
for k,n in modes.items():
 for c in (1,2,3):
  def idx(m):return (m,k,c)
  def signals(m,z):return {(t['signal'],t['s'],t['d']):t for t in tt[m,z,c]}
  for m in ms+['2022-12']:
   a=aa[idx(m)];ref=aa[m,'triple',c];l=signals(m,k);r=signals(m,'triple')
   assert len(l)==a['count'] and len(r)==ref['count']
   detail.append(dict(规则=n,成本档=c,月份=m,成交数=a['count'],净胜笔数=a['win'],月末U=a['eq'],净额U=a['net'],回撤=a['dd'],手续费U=a['fee'],滑点U=a['slip'],资金费净额U=a['fund'],新增笔数=len(l.keys()-r.keys()),新增净额U=total(l[i]for i in l.keys()-r.keys()),错过笔数=len(r.keys()-l.keys()),错过原单净额U=total(r[i]for i in r.keys()-l.keys()),整户较3R差额U=a['net']-ref['net']))
  rec=dict(代号=k,方案=n,成本档=c,**stats([idx(u)for u in ms]));summary.append(rec)
  if c==1:print(k,*[fmt(rec[v])for v in ['月均笔数','净胜率','月均净额','月中位','亏损月','最大回撤','多笔数','多毛额','多费滑','多净额','翻倍月']])
  a=aa[idx('连续')];t=tt[idx('连续')]
  carry.append(dict(方案=n,成本档=c,期末U=a['eq'],最大回撤=a['dd'],最低余额=a['low'],交易数=len(t),净胜率=100*a['win']/len(t),做多笔数=sum(z['d']==1 for z in t),做多净额U=total(z for z in t if z['d']==1),做空净额U=total(z for z in t if z['d']==-1),持仓时间占比=100*a['held']/a['samples'],最后开仓=t[-1]['entry']if t else '无'))
  for period in ('2023','2024','2025','2026','检验','新增'):
   group=[u for u in ms if u.startswith(period)] if period not in ['检验','新增']else(ms[22:]if period=='检验'else ['2022-12'])
   segments.append(dict(区间=period,方案=n,成本档=c,**stats([idx(m)for m in group])))
print('walk',co.Counter(choose.values()))
for c in [1,2,3]:
 a=stats([(m,k,c)for m,k in choose.items()]);segments.append(dict(区间='检验',方案='滚动选择',成本档=c,**a))
 print('wf',c,*[fmt(a[key])for key in ['月均净额','净胜率','亏损月','最大回撤','三项均达标']])
gaps=[]
for k in ['guard','triple']:
 tr=[r for m in ms for r in tt[m,k,1]]
 def minute(s):return int(s[11:13])*60+int(s[-2:])
 for h in range(24):
  def check(r):
   a=(minute(r['entry'])-h*60)%1440
   b=(minute(r['exit'])-minute(r['entry']))%1440
   return int(a<600),int((a+b)%1440<600),int(a<600 or a+b>=1440)
  missed=[check(t)for t in tr]
  ent,ex,aff=[sum(z)for z in zip(*missed)]
  gaps.append(dict(方案=modes[k],关机整点=h,开机整点=(h+10)%24,总笔数=len(tr),开仓落入关机时段=ent,退出落入关机时段=ex,开仓至退出涉及关机时段=aff,受影响比例=100*aff/len(tr)))
 z=gaps[-24:];print('off',k,len(tr),min(a['开仓落入关机时段']for a in z),max(a['开仓落入关机时段']for a in z),min(a['开仓至退出涉及关机时段']for a in z),max(a['开仓至退出涉及关机时段']for a in z),z[0])
for name,a in [('策略汇总',summary),('月度结果',detail),('年度与补测',segments),('连续699天',carry),('滚动前向',walk),('关机影响',gaps),('关键交易',output)]:write(name,a)
