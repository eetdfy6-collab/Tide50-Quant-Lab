from audit import *
import datetime as dt
K={'guard':2,'half':2.5,'triple':3,'plus':3.5,'quad':4}
book={};orders=co.defaultdict(list)
def val(i):return round(i,6)
def run():
 for lab in ['y23','y24','month','nov']:
  d=get('risk'+lab);v=co.defaultdict(list)
  earlier=get('a'+lab if lab!='nov' else 'nov');old={r['id']:r for r in earlier['accounts']}
  for t in d['trades']:v[t['id']].append(t)
  for r in d['accounts']:
   n=r['n'];k=K[n[2:].rstrip('23')];c=int(n[-1])if n[-1].isdigit()else 1;m=r['start'][:7];idx=(m,k,c)
   assert idx not in book
   book[idx]=r;ts=orders[idx]=v[r['id']]
   if c==1 and k in [2,3,4]:
    for field in ['net','dd','count','fee','slip','fund','win']:near(r[field],old[r['id']][field])
    assert ts==[i for i in earlier['trades']if i['id']==r['id']]
   assert r['count']==len(ts) and r['win']==sum(t['net']>0 for t in ts)
   near(r['eq'],50+sum(t['net']for t in ts))
   for fld in ['fund','fee','slip','net']:near(r[fld],sum(t[fld]for t in ts))
   for t in ts:
    q=t['q'];px=t['entryPrice'];b=t['exitPrice'];direction=t['d']
    assert r['start']<t['signal']<t['entry']<t['exit']<=r['end']
    assert abs(abs(px-t['take'])-k*abs(px-t['stop']))<(k+1.01)*(.1 if t['s']=='BTCUSDT'else .01)
    assert t['margin']<=.05*t['eq']+1e-7 and q*direction>0
    near(t['margin']*100,abs(q)*px);near(t['fee'],abs(q)*(px+b)*.0005*c)
    near(t['entryRaw']*(1+direction*.0006*c),px);near(t['exitRaw']*(1-direction*.0006*c),b)
    near(t['net'],q*(b-px)-t['fee']+t['fund']);near(t['goal'],max(4,.8*t['margin']))
    if c>1:assert t['fund']<=0
    if t['why']=='主动止盈':assert t['net']>=t['goal']-1e-7
 months=sorted(set(m for m,k,c in book if m>'2023'))
 assert len(months)==45 and len(book)==681
 wf={};history=[];result=[];detail=[];contrib=[]
 for i in range(22,45):
  m=months[i];prior=months[i-12:i]
  def num(x):return int(x[:4])*12+int(x[-2:])
  assert [num(j)for j in prior]==list(range(num(m)-12,num(m)))
  scores={k:st.mean(book[j,k,1]['net']for j in prior)for k in K.values()}
  wf[m]=max(scores,key=lambda k:(scores[k],-k))
  rec={'训练首月':prior[0],'训练末月':prior[-1],'检验月':m,'选中止盈倍数':wf[m],**{str(k)+'倍训练月均U':val(v)for k,v in scores.items()}}
  for c in [1,2,3]:
   a=book[m,wf[m],c]
   rec.update({str(c)+'档检验净额U':val(a['net']),str(c)+'档相对原版U':val(a['net']-book[m,2,c]['net'])})
  history.append(rec)
 print('selected',co.Counter(wf.values()))
 for (m,k,c),r in sorted(book.items()):
  detail.append({'年月':m,'止盈距离倍数':k,'成本档':c,'成交数':r['count'],'净赢数':r['win'],'月末权益U':val(r['eq']),'月净额U':val(r['net']),'最大回撤%':val(r['dd']),'手续费U':val(r['fee']),'滑点U':val(r['slip']),'资金费净收付U':val(r['fund']),'持仓分钟':r['held'],'前向选中':int(wf.get(m)==k)})
 for label,group in [('研究',months),('前向',months[22:]),('补测',['2022-11'])]:
  for k in ([2,3]if label=='补测'else list(K.values())+(['滚动']if label=='前向'else [])):
   for c in [1,2,3]:
    ids=[(m,wf[m]if k=='滚动'else k,c)for m in group];a=[book[j]for j in ids];ts=[t for j in ids for t in orders[j]]
    nets=[r['net']for r in a];u=sum(nets);tr=sorted([t['net']for t in ts],reverse=True);n=len(ts);win=sum(v>0 for v in tr)
    z={'区间':label,'止盈距离倍数':k,'成本档':c,'月数':len(a),'成交数':n,'净赢数':win,'净胜率%':val(100*win/n)if n else None,'每笔净额U':val(u/n)if n else None,'月均净额U':val(st.mean(nets)),'月中位数U':val(st.median(nets)),'最差月末U':val(50+min(nets)),'最大月内回撤%':val(max(r['dd']for r in a)),'盈利月数':sum(z>0 for z in nets),'亏损月数':sum(z<0 for z in nets),'翻倍月数':sum(z>=50 for z in nets),'持仓分钟占比%':val(100*sum(r['held']for r in a)/sum(r['samples']for r in a)),'月净额之和U':val(u),'手续费合计U':val(sum(t['fee']for t in ts)),'滑点合计U':val(sum(t['slip']for t in ts)),'资金费净收付合计U':val(sum(t['fund']for t in ts))}
    result.append(z)
    if label!='补测':
     three=[(sum(nets[i:i+3]),i) for i in range(len(a)-2) if num(group[i+2])-num(group[i])==2]
     high,index=max(three)
     yr,yt=max((sum(v for m,v in zip(group,nets)if m[:4]==y),y)for y in set(m[:4]for m in group))
     contrib.append({'区间':label,'止盈距离倍数':k,'成本档':c,'月净额之和U':val(u),**{'减去最佳'+str(j)+'笔后总额U':val(u-sum(tr[:j]))for j in [1,3,5,10]},'去最佳月后月均U':val((u-max(nets))/(len(a)-1)),'最佳连续三月始':group[index],'去最佳连续三月后月均U':val((u-high)/(len(a)-3)),'最佳年份':yt,'去最佳年份后月均U':val((u-yr)/sum(m[:4]!=yt for m in group))})
    print(label,k,c,n,*(round(z[s],3)for s in ['月均净额U','月中位数U','最差月末U','最大月内回撤%']),z['亏损月数'])
 for name,data in [('成本敏感性',result),('滚动前向',history),('利润集中度',contrib),('压力测试分月',detail)]:save('验证-'+name,data)
 print('checked',len(book),sum(len(z)for z in orders.values()))
 return result,history,contrib,detail
if __name__=='__main__':run()
