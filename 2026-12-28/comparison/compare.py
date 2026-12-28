from replay import *
def read(path):return list(csv.DictReader(path.open(encoding='utf-8-sig')))
def compare():
 derived=[]
 for n in ['A','LG','LGM','LGF']:
  dr=P(sys.argv[1]).resolve()/'range27'
  prefix='确认' if n=='LGF' else ''
  acct=read(here/'original.csv' if n=='A' else dr/(prefix+'账户.csv'))
  trades=read(here/'trades.csv' if n=='A' else dr/(prefix+'交易.csv'))
  def account(g,mode):
   row,=[z for z in acct if z['n']==mode and z['g']==g]
   return row
  def end(g,mode):
   a=account(g,mode)
   return float(a['end' if n=='A' else 'eq'])
  a=account('carry',n)
  t=[z for z in trades if z['g']=='carry' and z['n']==n];assert len(t)==int(a['count'])
  total=end('carry',n)-100;assert abs(sum(float(r['net']) for r in t)-total)<1e-6
  assert int(a['ticks' if n=='A' else 'samples'])==699*1440
  assert all(float(z['net'])>=float(z['goal'])-1e-6 for z in t if z['why']=='主动止盈')
  bymonth=collections.Counter(z['entry'][:7] for z in t)
  for tag,sign in [('全部',0),('多',1),('空',-1)]:
   part=[z for z in t if not sign or sign*float(z['q'])>0]
   money=[float(z['net']) for z in part]
   wins=sum(x>0 for x in money)
   if not sign:assert wins==int(a.get('w',a.get('win')))
   pf=sum(z for z in money if z>0)/(-sum(z for z in money if z<0))
   row=dict(版本=n,方向=tag,笔数=len(money),盈利=wins,净胜率=round(100*wins/len(money),4),净损益=round(sum(money),6),盈利因子=round(pf,4))
   row.update(dict(期末=round(total+100,6),最大回撤=round(float(a['dd']),4),月均开仓=round(len(money)/23,4),最高月开仓=max(bymonth.values()),达标月=sum(q>=40 for q in bymonth.values()),双倍费用期末=round(end('carry',n+'2'),6),单跑2025期末=round(end('y25',n),6),单跑2026前11月期末=round(end('y26',n),6)))
   if sign:
    for k in list(row)[7:]:row[k]=''
   derived.append(row)
   print('PASS',n,tag,len(money),wins,round(sum(money),2),round(pf,2))
 put('comparison.csv',table(derived))
 book=read(here/'windows.csv')
 v=read(here/'windows-trades.csv')
 for name in ['LG','LG2','LGM','LGM2']:
  group=[r for r in book if r['mode']==name]
  assert len(group)==46
  for r in group:
   items=[z for z in v if z['n']==name and z['start']==r['start']]
   assert len(items)==int(r['trades']) and abs(sum(float(z['net']) for z in items)+100-float(r['balance']))<1e-6
 print('PASS comparison',len(derived),'rows',len(book),'windows',len(v),'study trades')
if __name__=='__main__':compare()
