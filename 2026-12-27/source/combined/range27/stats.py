from pathlib import Path
import sys,io,csv,collections,numpy as np
D=Path('range27')
def load(k):
 with (D/(k+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def save(k,b):
 p=D/k
 if '--check'not in sys.argv:p.write_bytes(b)
 assert p.read_bytes()==b,p
def export(k,z):
 f=io.StringIO(newline='');w=csv.DictWriter(f,list(z[0]));w.writeheader();w.writerows(z);save(k+'.csv',f.getvalue().encode('utf-8-sig'))
def total(z,k='net'):return sum(float(i[k])for i in z)
def win(z,k='net'):return sum(float(i[k])>0 for i in z)
def avg(z,k='net'):return total(z,k)/len(z)if z else None
def group(z,fn):
 b=collections.defaultdict(list)
 for i in z:b[fn(i)].append(i)
 return b
def pick(z,**kw):return [i for i in z if all(i[k]==v for k,v in kw.items())]
def one(z,**kw):
 a=pick(z,**kw);assert len(a)==1
 return a[0]
def near(x,y):assert abs(x-y)<1.e-6
years=['y23','y24','y25','y26'];names=['LG','LGB','LGR','LGM','LGD','LGN']
if __name__=='__main__':
 a=load('账户');tr=load('交易');m=load('连续月末');yes=load('定时观察')
 rows=[];detail=[];effects=[];labels=[];months=[];hit=[]
 for i in a:
  g,n=i['g'],i['n'];b=pick(tr,n=n,g=g);r=pick(b,type='range')
  assert len(b)==int(i['count'])
  near(total(b)+100,float(i['eq']))
  q=pick(m,方案=n)
  den=len(b);assert den>0
  rows.append(dict(段=g,版本=n,期末=i['eq'],盈利=win(b),笔数=den,净胜率=win(b)/den*100,净额=total(b),最大回撤=i['dd'],笔均=avg(b),持仓占比=100*float(i['held'])/float(i['samples']),双仓占比=100*float(i['dual'])/float(i['samples']),月均=den/23 if g=='carry'else '',达40月=sum(int(j['开单'])>=40 for j in q)if g=='carry'else '',震荡数=len(r),震荡盈利=win(r),震荡净额=total(r),趋势净额=total(b)-total(r),震荡毛额=total(r,'gross'),震荡手续费=total(r,'fee'),震荡滑点=total(r,'slip'),震荡资金费=total(r,'fund')))
  for k,fn in [('总计',lambda v:'全部'),('退出',lambda v:v['why']),('币种方向',lambda v:v['s'][:3]+('多'if v['d']=='1'else '空'))]:
   for t,z in group(r,fn).items():
    detail.append(dict(段=g,版本=n,分法=k,名称=t,笔数=len(z),盈利=win(z),盈利率=100*win(z)/len(z),净额=total(z),毛额=total(z,'gross'),平均净额=avg(z),等额净均=avg(z,'fixed'),手续费=total(z,'fee'),滑点=total(z,'slip'),资金费=total(z,'fund')))
  if n in ['LG','LG2','LGR','LGR2']:continue
  ref=pick(tr,g=g,n='LG2'if n.endswith('2')else 'LG')
  def index(y):
   kv={(z['signal'],z['s'],z['d'],z['type'],z['setup']):z for z in y};assert len(kv)==len(y);return kv
  x=index(ref);y=index(b)
  for k in sorted(x.keys()|y.keys()):
   l=x.get(k);h=y.get(k)
   kind='震荡新增' if k[3]=='range'else '趋势新增'if not l else '趋势漏单'if not h else '同进同出'if(l['entry'],l['exit'])==(h['entry'],h['exit'])else '退出改变'
   diff=(float(h['net'])if h else 0)-(float(l['net'])if l else 0)
   labels.append(dict(段=g,版本=n,信号=k[0],币=k[1],类型=k[3],方向=k[2],分组=kind,差额=diff))
  for k,z in group(pick(labels,段=g,版本=n),lambda v:v['分组']).items():
   effects.append(dict(段=g,版本=n,分类=k,笔数=len(z),变化=total(z,'差额')))
  near(total(pick(effects,段=g,版本=n),'变化'),total(b)-total(ref))
 for g in years+['四段','carry','recent']:
  z=[i for i in yes if (i['段'] in years if g=='四段'else i['段']==g)]
  for status in ['震荡','其他']:
   for allowed in ['全部','可达标']:
    v=pick(z,分类=status)
    if allowed=='可达标':v=pick(v,可达标='1')
    if not v:continue
    hit.append(dict(段=g,分类=status,门槛=allowed,数量=len(v),三小时方向=avg(v,'三小时方向')*100,三小时净均=avg(v,'三小时净额'),六小时回中线=avg(v,'六小时回中线')*100,六小时净均=avg(v,'六小时净额'),六小时胜率=100*win(v,'六小时净额')/len(v)))
 for n in ('LG','LGM','LGR','LGD'):
  for y in pick(m,方案=n):
   x=pick(m,方案='LG',月份=y['月份'])[0]
   months.append(dict(版本=n,月份=y['月份'],月初=y['月初权益'],开单=y['开单'],月末=y['月末权益'],本月变化=y['变动'],基准月末=x['月末权益'],基准开单=x['开单']))
 for k,v in [('总览',rows),('震荡归因',detail),('换单明细',labels),('换单汇总',effects),('方向识别',hit),('月度',months)]:export(k,v)
 print('PASS attribution',len(rows),len(detail),len(labels),len(hit),len(months))
