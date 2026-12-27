from pathlib import Path
import sys
p=Path('fade/audit.py').read_text('utf8')
exec(compile(p[:p.index('records=[];')],'fade/audit.py','exec'))
from common import export,group,load
days={i['版本'][0]:i['贡献最大日']for i in load('停开集中度') if i['版本'] in ('UG','LG')}
z=read(out/'leave.json')
ref=read(out/'skip'/'carry.json')
for key in ['accounts','trades']:
 assert [i for i in z[key] if 'O' not in i['n']]==[i for i in ref[key] if 'C' not in i['n']]
by=group(z['trades'],lambda i:i['id'])
b={a['n']:a for a in z['accounts']}
for n,a in b.items():
 x=by[a['id']];check(a,x)
 if 'O' in n:assert not any(r['signal'][:10]==days[n[0]]for r in x)
for i in z['decisions']:
 if 'O' in i['n'] and i['signal'][:10]==days[i['n'][0]]:assert not i['yes']
r=[]
for n in 'UL':
 for s in ('','2'):
  x,y,u,v=[b[n+j+s]for j in ('','G','O','GO')]
  row=dict(基准=n+s,排除信号日=days[n],基准余额=x['eq'],筛选余额=y['eq'],原改善=y['eq']-x['eq'],重跑基准=u['eq'],重跑筛选=v['eq'],重跑改善=v['eq']-u['eq'],重跑基准回撤=u['dd'],重跑筛选回撤=v['dd'])
  print(row);r.append(row)
export('剔除单日复跑',r)
print('PASS omitted both',len(b),len(z['trades']))
