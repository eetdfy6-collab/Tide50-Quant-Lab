from report import *
from audit import get,near
def pair(k=1):
 t=[r for lab in ['ay23','ay24','amonth']for r in get(lab)['trades']]
 def trades(n):return {(r['signal'],r['s'],r['d']):r for r in t if r['n']=='LG'+n+('2'if k==2 else '')}
 a,b=trades('guard'),trades('triple')
 assert len(a)==pick('guard',k)['trades'] and len(b)==pick('triple',k)['trades']
 rows=[]
 for key in sorted(a.keys()|b.keys()):
  u=a.get(key,{});v=b.get(key,{})
  r={'成本倍数':k,'信号时间':key[0],'合约':key[1],'方向':'多'if key[2]==1 else '空'}
  for name,val in [('原版',u),('三倍',v)]:
   for zh,cn in zip('入场 出场 原因 净盈亏U'.split(),'entry exit why net'.split()):r[name+zh]=val.get(cn,'')
  r['差额U']=v.get('net',0)-u.get('net',0);rows.append(r)
 near(sum(i['差额U']for i in rows),pick('triple',k)['inc'])
 for tag,fn in [('止盈',lambda r:r['原版原因']=='主动止盈'),('其它',lambda r:r['原版原因']and r['原版原因']!='主动止盈'),('新单',lambda r:not r['原版原因'])]:
  keep=[r for r in rows if fn(r)];print(tag,len(keep),round(sum(r['差额U']for r in keep),3))
  if tag=='止盈':
   for why in set(i['三倍原因']for i in keep):
    a1=[i for i in keep if i['三倍原因']==why]
    print(why,len(a1),round(sum(r['差额U']for r in a1),3))
 for yr in ('2023','2024','2025','2026',''):
  c=[r for r in monthly if r['code']=='triple' and r['cost']==k and r['month']!='2022-10' and r['month'].startswith(yr)]
  if not yr:c=sorted(c,key=lambda r:-r['diff'])[1:]
  print(yr or 'omit1',len(c),*(round(st.mean(r['net']-s*r['diff']for r in c),3) for s in (1,0)),round(st.mean(r['diff']for r in c),3))
 print('top',[(r['month'],round(r['diff'],2)) for r in sorted([r for r in monthly if r['code']=='triple' and r['cost']==k and r['month']!='2022-10'],key=lambda r:-r['diff'])[:4]])
 print('max trades',max(r['count']for r in monthly if r['code']=='triple' and r['cost']==k))
 for s,d in sorted(set((r['合约'],r['方向'])for r in rows)):
  t=[r for r in rows if r['合约']==s and r['方向']==d];print(s,d,len(t),*(round(sum(r[name+'净盈亏U']or 0 for r in t),2)for name in ('原版','三倍')))
 return rows
if __name__=='__main__':save('50U月度翻倍研究-退出逐笔对照',pair(1)+pair(2))
