from stats import *
branches=[read('runs/branch-'+f+'.json') for f in files]
b_ac=[r for p in branches for r in p['accounts']]
b_tr=[r for p in branches for r in p['trades']]
old=list(csv.DictReader(Path('ref/retest.csv').open(encoding='utf-8-sig')))
ref={(i['id'],i['entry'],i['s']):i for i in old}
z=cut(subset(b_tr,'main','A'),type='retest')
assert len(z)==len(ref)==210
for i in z:
 r=ref[i['id'],i['entry'],i['s']]
 assert r['source']==i['origin'] and i['signal']==r['signal'] and i['setup']==r['origin'] and i['exit']==r['exit']
 near(i['net'],float(r['net']))
assert len(b_ac)==84*8
branch_ledger=defaultdict(list)
for i in b_tr:branch_ledger[i['id']].append(i)
for a in b_ac:
 z=branch_ledger[a['id']]
 near(tot(z)+100,a['eq'])
 assert len(z)==a['count'] and wins(z)==a['win']
 if a['n'][0]=='A':
  assert [{k:v for k,v in i.items() if k!='nextOK'} for i in book[a['id']]]==[{k:v for k,v in i.items() if k!='origin'} for i in z]
 for i in z:
  near(i['net'],i['gross']-i['slip']-i['fee']+i['fund'])
  assert i['why']!='主动止盈' or i['net']>=i['goal']-1e-7
  assert i['margin']<=i['eq']*.05+1e-7
  if i['type']=='retest':assert a['n'][0] not in ['R','F' if i['origin']=='fast' else 'C']
b_report=[];b_origin=[]
for g in groups:
 for cost in ['','2']:
  order=lambda n:sorted(subset(b_ac,g,n+cost),key=lambda r:r['start'])
  base=order('A')
  orig=subset(b_tr,g,'A'+cost)
  for kind in ['fast','breakout','retest-fast','retest-breakout','wait','pullback']:
   rows=[r for r in orig if (r['type']+('-'+r['origin'] if r['type']=='retest' else ''))==kind]
   b_origin.append(dict(g=g,n='A'+cost,kind=kind,count=len(rows),win=wins(rows),wr=100*wins(rows)/len(rows) if rows else None,gross=tot(rows,'gross'),fee=tot(rows,'fee'),slip=tot(rows,'slip'),fund=tot(rows,'fund'),net=tot(rows)))
  for method,title in {'A':'保留原版','F':'跳过快速突破转回踩','C':'跳过普通确认转回踩','R':'跳过两类转回踩'}.items():
   a=order(method)
   assert [(i['start'],i['end']) for i in a]==[(i['start'],i['end']) for i in base]
   d=[i['eq']-j['eq'] for i,j in zip(a,base)]
   lo,hi=ci(d);eq=[r['eq'] for r in a];cnt=tot(a,'count');w=tot(a,'win')
   b_report.append(dict(g=g,n=method+cost,title=title,periods=len(a),trades=cnt,wins=w,wr=100*w/cnt if cnt else None,net=tot(a),avg=tot(a)/cnt if cnt else None,mean=mean(eq),median=median(eq),worst=min(eq),worstDelta=min(eq)-min(i['eq'] for i in base),dd=max(i['dd'] for i in a),delta=mean(d),ci025=lo,ci975=hi,profit=sum(x>100 for x in eq),reb=mean(i['reb'] for i in a),
    exposure=100*tot(a,'held')/tot(a,'samples'),enough=sum(i['count']>=40 for i in a),good=sum(i['count']>0 and 4*i['win']>=3*i['count'] for i in a),both=sum(i['count']>=40 and 4*i['win']>=3*i['count'] for i in a)))
csvout('转回踩整户比较',b_report)
csvout('原版按来源拆分',b_origin)
csvout('转回踩分段账户',b_ac)
csvout('转回踩原始210笔',sorted(cut(subset(b_tr,'main','A'),type='retest'),key=lambda i:i['entry']),dict(basic,origin='等待前信号',setup='等待开始时间'))
print('PASS 210 retest origins /',len(b_ac),'branch accounts /',len(b_tr),'branch records incl. repeated baseline')
print('PASS distinct experiments',len(ac)+len(b_ac)*3//4,'runs',len(tr)+sum(i['n'][0]!='A' for i in b_tr),'rows')
if not check:
 for g in ['dev','check','main','month','second24','june24','recent']:
  print(g)
  for n in 'AFCR':
   r=cut(b_report,g=g,n=n)[0];s=cut(b_report,g=g,n=n+'2')[0]
   print(n,*[round(r[k],3) if r[k]!=None else '-' for k in 'trades wins wr net avg mean median worst dd delta ci025 ci975 reb exposure enough good both profit'.split()],*[round(s[k],3) for k in ['mean','delta','worstDelta','both']])
  print([(r['kind'],r['count'],fmt(r['net'])) for r in cut(b_origin,g=g,n='A') if r['kind'].startswith('retest')])
