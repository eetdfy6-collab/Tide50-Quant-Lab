from stats import *
ledger=load('反证交易')
out=[];summary=[]
for g in years+['carry','recent']:
 for side in ('','2'):
  original=fetch(g,'sL'+side)
  for variant in ['K','S']:
   changed=[i for i in ledger if i['n']==variant+side and i['g']==g]
   def select(a):
    ans={(i['signal'],i['s'],i['type'],i['d'],i['setup']):i for i in a}
    assert len(ans)==len(a)
    return ans
   p=select(original);q=select(changed);details=[]
   for k in sorted(set(p)|set(q)):
    a=p.get(k);b=q.get(k);x=a or b
    rec=dict(段=g,对照=variant+side,信号=k[0],币=k[1],类型=k[2],方向=k[3],分类='新增' if not a else '失去' if not b else '保留',
      原开仓=a['entry'] if a else '',新开仓=b['entry'] if b else '',原净额=float(a['net']) if a else 0.,新净额=float(b['net']) if b else 0.,
      原折算=float(a['fixed']) if a else 0.,新折算=float(b['fixed']) if b else 0.)
    rec['净差额']=rec['新净额']-rec['原净额'];rec['等额差']=rec['新折算']-rec['原折算']
    out.append(rec);details.append(rec)
   close(tot(details,'净差额'),tot(changed)-tot(original))
   bins=group(details,lambda i:i['分类'])
   for typ in ['失去','新增','保留']:
    b=bins[typ]
    row=dict(段=g,对照=variant+side,分类=typ,交易=len(b),原盈利=sum(i['原净额']>0 for i in b),新盈利=sum(i['新净额']>0 for i in b),净变化=tot(b,'净差额'),等额变化=tot(b,'等额差'))
    summary.append(row)
    if g=='carry' and side=='':print(row)
export('窗口影响',summary);export('窗口换单',out)
print('PASS timing',len(out),len(summary))
