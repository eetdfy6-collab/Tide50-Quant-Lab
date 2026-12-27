from pathlib import Path
import csv,os,math
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError('assertions required')
def read(n):
 with open(n+'.csv',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
tr=read('交易账本');bal=read('逐期余额');base=read('各方案对照')
def cents(x):return round(x,2)
def add(xs,k):return sum(float(i[k]) for i in xs)
assert len(bal)==1386 and len(tr)==17312
for v in 'OHMPCTS':
 a=[i for i in bal if i['n']==v and i['g']=='month']
 b=[i for i in tr if i['n']==v and i['g']=='month']
 assert len(a)==23 and max(int(i['count']) for i in a)<40
 assert abs(add(a,'eq')-2300-add(b,'net'))<1e-5
 assert abs(add(b,'gross')-add(b,'slip')-add(b,'fee')+add(b,'fund')-add(b,'net'))<1e-5
 assert all(float(i['net'])+1e-7>=max(4,.8*float(i['margin'])) for i in b if i['why']=='主动止盈')
 if v=='H':
  assert (len(b),sum(float(i['net'])>0 for i in b),cents(add(a,'eq')/23),cents((add(a,'reb')-max(float(i['reb']) for i in a))/22))==(446,189,94.29,97.96)
  assert [cents(add([i for i in b if i['d']==d],'net')) for d in ('1','-1')]==[-229.64,98.36]
p=read('确认后固定一小时')
for g in ['month','2024','hold23']:
 q=[i for i in p if (i['signal'].startswith('2024') if g=='2024' else i['g']==g) and i['state']=='计入']
 for i in q:
  assert int(i['wait'])==int(i['second'])+1
  assert abs(float(i['lateGross'])-float(i['lateFee'])-float(i['lateSlip'])+float(i['lateFunding'])-float(i['late1']))<1e-6
 result=(len(q),sum(float(i['late1'])>0 for i in q),cents(add(q,'late1')),cents(add(q,'late2')))
 assert result=={'month':(20,9,-19.36,-41.36),'2024':(20,8,-40.12,-62.07),'hold23':(0,0,0,0)}[g]
 print('PASS',g,*result)
assert len([i for i in base if i['group']=='自然月' and float(i['eq'])>100])==0
print('PASS 7 rules, 23 months, 0 reached 40 trades')
