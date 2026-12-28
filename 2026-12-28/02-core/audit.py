from timing import *
from collections import Counter,defaultdict
import sys,itertools,hashlib
def base(path):
 which={'y23':'y23','y24':'y24','y25':'years','y26':'years','early22':'winter','carry':'carry','recent':'recent'}
 a={};tr=[]
 for f in set(which.values()):
  z=json.loads((path/'range27'/'out'/(f+'.json')).read_bytes())
  for i in z['accounts']:
   if i['g'] in which and i['n']in ('LG','LG2'):a[i['id']]=[i['eq'],i['dd'],i['count']]
  for i in z['trades']:
   if i['g'] in which and i['n']in ('LG','LG2'):tr.append([i[k]for k in 'id s d signal entry exit why net fee fund entryPrice exitPrice'.split()])
 assert len(a)==14
 (p/'baseline.json').write_text(json.dumps([a,sorted(tr)],ensure_ascii=False),encoding='utf8')
def close(a,b):assert abs(a-b)<1e-6,(a,b)
def audit(include=True):
 run();aa=[];tt=defaultdict(list);stat=[];monthly=[];impact=[];direction=[];shocks=[];basecheck=[]
 for f in ['carry','y23','y24','winter']+(['external']if include else []):
  z=data(f)
  if f!='external' and (p/'risk'/('winter.json')).exists():
   r=data('risk/'+f)
   for item in ['accounts','trades']:
    old=[a for a in z[item]if a['n'].rstrip('2')in ['LG','LGguard']]
    assert old==[a for a in r[item]if a['n'].rstrip('2')in ['LG','LGguard']]
    z[item].extend(a for a in r[item]if a['n'].rstrip('2')not in ['LG','LGguard'])
   if f=='carry':
    out=[]
    for j in range(23):
     m=f'{2025+j//12}-{1+j%12:02}';allrows=[x for x in r['supply']if m in [x['signal'][:7],x['upper'][:7]]]
     out.append(dict(month=m,all_signals=len(allrows),in_LG=sum(t['active']for t in allrows),longs=sum(t['dir']==1 for t in allrows),shorts=sum(t['dir']==-1 for t in allrows)))
    save('supply',out)
  aa+=z['accounts']
  for t in z['trades']:tt[t['id']].append(t)
 b,prev=data('baseline')
 assert len(aa)==len(set(i['id']for i in aa))
 for i in aa:
  g=i['g'];n=i['n'];id=i['id'];cost=2 if n.endswith('2')else 1;k=n.rstrip('2');z=tt[id]
  if g!='external' and k=='LG':
   for a,e in zip([i['eq'],i['dd'],i['count']],b[id]):close(a,e)
   for t in z:basecheck.append([t[q]for q in 'id s d signal entry exit why net fee fund entryPrice exitPrice'.split()])
  assert len(z)==i['count']and sum(t['net']>0 for t in z)==i['win']
  close(sum(t['net']for t in z)+100,i['eq']);close(sum(t['fee']for t in z),i['fee']);close(sum(t['fund']for t in z),i['fund'])
  for t in z:
   assert t['signal']<t['entry']<t['exit']and t['margin']<=t['eq']*.05+1e-7
   close(t['margin']*100,abs(t['q'])*t['entryPrice'])
   close(t['fee'],abs(t['q'])*(t['entryPrice']+t['exitPrice'])*cost*F)
   close(t['q']*(t['exitPrice']-t['entryPrice'])-t['fee']+t['fund'],t['net'])
   close(t['entryRaw']*(1+t['d']*SL*cost),t['entryPrice']);close(t['exitRaw']*(1-t['d']*SL*cost),t['exitPrice'])
   if t['why']=='主动止盈': assert t['net']>=max(4,.8*t['margin'])-1e-7
  obs=i['obs'];c=dict(g=g,rule=k,cost=cost)
  streak=max((len(list(a))for neg,a in itertools.groupby(z,lambda t:t['net']<0)if neg),default=0)
  v={**c,'count':len(z),'wins':i['win'],'winrate':100*i['win']/len(z)if z else None,'end':i['eq'],'dd':i['dd'],'firstLow':obs['firstLow'],'low':i['low'],'longs':sum(t['d']==1 for t in z),'worstPct':min((100*t['net']/t['eq']for t in z),default=None),'worstU':min((t['net']for t in z),default=None),'lossRun':streak,'dualMin':i['dual'],'fees':i['fee'],'slip':i['slip'],'fund':i['fund'],'avgMonth':None,'maxMonth':None,'months40':None}
  if g=='carry':
   ct=[]
   for j in range(23):
    month=f'{2025+j//12}-{1+j%12:02}';m=[t for t in z if t['entry'].startswith(month)];ct.append(len(m))
    monthly.append({**c,'month':month,'trades':len(m),'wins':sum(t['net']>0 for t in m),'net_by_entry':sum(t['net']for t in m),'long':sum(t['d']>0 for t in m),'at_least_40':len(m)>=40})
   assert sum(ct)==len(z)
   v.update(avgMonth=len(z)/23,maxMonth=max(ct),months40=sum(a>=40 for a in ct))
  stat.append(v)
  for h in ['0.01','0.03','0.05','0.1']:
   if h in obs:shocks.append({**c,'jump':h,**obs[h]})
  for sym in ['BTCUSDT','ETHUSDT']:
   for d in [1,-1]:
    m=[t for t in z if t['s']==sym and t['d']==d]
    direction.append({**c,'symbol':sym,'side':d,'count':len(m),'wins':sum(t['net']>0 for t in m),'net':sum(t['net'] for t in m),'net500':sum(500*t['net']/abs(t['q']*t['entryPrice'])for t in m)})
  before=tt[id.rsplit('_',1)[0]+'_LG'+('2'if cost==2 else '')]
  def bysignal(r):
   ret={(t['k'],t['d']):t for t in r};assert len(ret)==len(r);return ret
  a0= bysignal(before);a1=bysignal(z)
  for status,arr in [('added',[a1[u]for u in sorted(a1.keys()-a0.keys())]),('removed',[a0[u]for u in sorted(a0.keys()-a1.keys())])]:
   impact.append({**c,'action':status,'trades':len(arr),'wins':sum(t['net']>0 for t in arr),'losses':sum(t['net']<0 for t in arr),'profit':sum(max(t['net'],0)for t in arr),'loss':sum(min(t['net'],0)for t in arr),'net500':sum(500*t['net']/abs(t['q']*t['entryPrice'])for t in arr),'shorts':sum(t['d']<0 for t in arr),'longs':sum(t['d']>0 for t in arr)})
 assert len(prev)==len(basecheck)
 for v,r in zip(prev,sorted(basecheck)):
  assert v[:7]==r[:7]
  for a,e in zip(v[7:],r[7:]):close(a,e)
 save('accounts',stat);save('months',monthly);save('comparison',impact);save('direction',direction);save('jump',shocks)
 print('audit OK',len(aa),'accounts',sum(i['count']for i in aa),'roundtrips',len(basecheck),'matched baselines',len(prev),'historical (includes overlaps)')
 return stat
if __name__=='__main__':
 if len(sys.argv)>1 and not sys.argv[1].startswith('--'):base(Path(sys.argv[1]))
 audit('--partial'not in sys.argv)
