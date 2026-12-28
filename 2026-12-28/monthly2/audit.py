from diag import *
import sys,math
def get(f):return json.loads((p/(f+'.json')).read_bytes())
def near(a,b):assert abs(a-b)<1e-6,(a,b)
names=dict(guard='原版 LGguard',impulse='上轮强势突破多',high='加日高条件',volume='加三倍成交量',strong='日高与三倍量同时满足',touch='日高突破后首次回踩',touchvol='放量突破日高后首次回踩',release='重启原本禁用的放量突破多',renew='上涨整理后再突破',both='三类精选多单合并',down='ETH 放量跌破小时低点',deep='ETH 放量再破日低',bounce='ETH 下破后首次反弹失败',bouncevol='ETH 放量下破后反弹失败',drift='ETH 下行整理后再破位',bilateral='放量破日高做多与 ETH 破日低做空',aligned='双向放量突破加双币趋势一致')
names.update(regime='ETH 破日低加原环境过滤',btclow='ETH 破日低加 BTC 破小时低点',doublegate='ETH 破日低同时加两道过滤',quiet='仅当账户空仓才加 ETH 破日低',confirm='ETH 破日低后再等 5 分钟',triple='原版止盈改为 3 倍止损距离',quad='原版止盈改为 4 倍止损距离',trail='达标后回吐四分之一再止盈')
def load(files,check=True):
 aa={};tt=co.defaultdict(list);matched=0
 for f in files:
  def attach(d):
   for x in d['accounts']:
    if x['id']in aa:assert x==aa[x['id']]
    else:aa[x['id']]=x
   r=co.defaultdict(list)
   for x in d['trades']:r[x['id']].append(x)
   for k,v in r.items():
    if k in tt:assert tt[k]==v
    else:tt[k]=v
  attach(get(f))
  if (p/('s'+f+'.json')).exists():attach(get('s'+f))
  if (p/('a'+f+'.json')).exists():attach(get('a'+f))
  if f=='oct' or not check:continue
  old=json.loads((p.parent/'double50'/(f+'.json')).read_bytes())
  for a in old['accounts']:
   if a['n'].rstrip('2')in ('LGguard','LGimpulse'):
    k=a['id'];assert a==aa[k],k
    v=[t for t in old['trades']if t['id']==k];assert v==tt[k]
    matched+=len(v)
 print('matched trades',matched)
 base=[r for r in aa.values()if r['n']=='LGguard'];out=[];extra=[];impact=[]
 for k,r in aa.items():
  tr=tt[k];tag=r['n'][2:].rstrip('2');cost=2 if r['n'].endswith('2') else 1;m=r['start'][:7];ctrl=m=='2022-10';stamp=dict(code=tag,strategy=names[tag],month=m,cost=cost)
  assert r['g']=='month'and r['count']==len(tr)and r['win']==sum(t['net']>0 for t in tr)
  if tr:near(min(tr,key=lambda x:x['seq'])['eq'],50)
  near(50+sum(t['net']for t in tr),r['eq'])
  for q in ['fee','slip','fund']:near(sum(t[q]for t in tr),r[q])
  for t in tr:
   if tag=='confirm'and t['type']=='impulse':
    import datetime as dt
    assert (dt.datetime.fromisoformat(t['entry'])-dt.datetime.fromisoformat(t['signal'])).total_seconds()==360
   if tag in ('triple','quad'):
    tick=.1 if t['s']=='BTCUSDT'else .01;factor=3 if tag=='triple'else 4
    assert abs(abs(t['entryPrice']-t['take'])-factor*abs(t['entryPrice']-t['stop']))<(factor+1.01)*tick
   q=t['q'];d=t['d'];a=t['entryPrice'];b=t['exitPrice']
   assert q*d>0 and t['margin']<=t['eq']*.05+1e-7
   assert r['start']<t['signal']<t['entry']<t['exit']<=r['end']
   near(t['margin']*100,abs(q)*a);near(t['goal'],max(4,.8*t['margin']))
   near(q*(b-a)-t['fee']+t['fund'],t['net'])
   near(t['fee'],abs(q)*(a+b)*.0005*cost);near(t['entryRaw']*(1+.0006*d*cost),a);near(t['exitRaw']*(1-.0006*d*cost),b)
   if t['why']=='主动止盈':assert t['net']+1e-7>=t['goal']
  def idx(a):
   q={(t['s'],t['signal'],t['d']):t for t in a};assert len(q)==len(a);return q
  ref=k.rsplit('_',1)[0]+'_LGguard'+('2'if cost==2 else '')
  orig=idx(tt[ref]);new=idx(tr)
  added=[t for i,t in new.items()if i not in orig];miss=[t for i,t in orig.items()if i not in new]
  own=[t for t in tr if t['type']in ('impulse','renew','touch','release')]
  for change,arr in [('新增',added),('错过',miss)]:
   for t in arr:
    impact.append(dict(**stamp,change=change,**{i:t[i]for i in 's d type signal entry exit why net gross fee slip fund eq'.split()}))
  for t in own:extra.append(dict(**stamp,**{i:t[i]for i in 's d type signal entry exit why net gross fee slip fund eq'.split()}))
  sn=lambda a:sum(t['net']for t in a)
  out.append(dict(**stamp,count=r['count'],win=r['win'],eq=r['eq'],net=r['net'],dd=r['dd'],low=r['low'],fee=r['fee'],slip=r['slip'],fund=r['fund'],held=r['held'],dual=r['dual'],double=int(r['eq']>=100),allpass=int(r['eq']>=100 and r['count']>=40 and r['win']*4>=3*r['count']),own=len(own),ownnet=sn(own),ownwin=sum(t['net']>0 for t in own),add=len(added),addednet=sn(added),miss=len(miss),missnet=sn(miss),diff=r['eq']-aa[ref]['eq']))
 stats=[]
 for code in names:
  for cost in [1,2]:
   sel=[r for r in out if r['code']==code and r['cost']==cost and r['month']!='2022-10']
   if not sel:continue
   def add(k):return sum(x[k]for x in sel)
   n=len(sel);v=[x['net']for x in sel];top=max(sel,key=lambda z:z['net']);bot=min(sel,key=lambda z:z['net'])
   stat=dict(code=code,title=names[code],cost=cost,months=n,trades=add('count'),win=add('win'),wr=100*add('win')/add('count'),permonth=add('count')/n,pertrade=add('net')/add('count'),mean=st.mean(v),median=st.median(v),best=top['eq'],bestmonth=top['month'],worst=bot['eq'],worstmonth=bot['month'],dd=max(x['dd']for x in sel),lowest=min(x['low']for x in sel),profit=sum(t>0 for t in v),loss=sum(t<0 for t in v),flat=v.count(0),double=add('double'),n40=sum(x['count']>=40 for x in sel),allpass=add('allpass'),gross=(add('net')+add('fee')+add('slip')-add('fund'))/n,costU=(add('fee')+add('slip'))/n,front=sum(x['net']for x in sel if x['month']<'2025')/22,last=sum(x['net']for x in sel if x['month']>='2025')/23,own=add('own'),ownwin=add('ownwin'),ownnet=add('ownnet'),added=add('add'),miss=add('miss'),missnet=add('missnet'),inc=add('diff'),better=sum(x['diff']>1e-7 for x in sel),worse=sum(x['diff']< -1e-7 for x in sel),minusevent=add('diff')-max(x['diff']for x in sel))
   stats.append(stat)
   if cost==1:print(code,*(round(stat[f],2) for f in 'permonth wr mean median best worst loss double own ownnet inc better worse'.split()))
 return out,stats,extra,impact
if __name__=='__main__':
 files=sys.argv[1:]or['y23','y24','month','oct'];a,b,c,d=load(files)
 if len(files)==4:
  assert len(a)==46*2*len(names) and all(k['months']==45 for k in b)
  for name,z in [('accounts',a),('stats',b),('newtrades',c),('changes',d)]:save(name,z)
  print('checked',len(a),sum(r['count']for r in a),len(c))

