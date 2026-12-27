from pathlib import Path
import sys
src=Path('peer/audit.py').read_text('utf8')
exec(compile(src[:src.index("steps=[idx")],'peer/audit.py','exec'))
import statistics as st
empty={}
for s in bars:
 z=read(Path('room/jan',s[:3]+'.json'))
 empty[s]={z['start']//60000-start+i for i,r in enumerate(z['deals']) if r[4]==0}
def test(s,j,k):
 m,t,f,_=bars[s];x=t[j,0];last=t[k,0]
 q=500/(x*1.0006)
 assert k>j and np.isfinite(last)
 carry=-sum(f[r]*q*m[r-1,3] for r in range(j-j%480+480,k+1,480))
 gross=q*(last-x)
 net=q*(last*.9994*.9995-x*1.0006*1.0005)+carry
 return gross,net
r=[];stats=[]
for g in ('carry','y23','y24','recent'):
 z=read(out/('out/'+g+'.json' if g in ('carry','recent') else g+'.json'))
 pool=[i for i in z['trades'] if i['n']=='A' and i['d']==1]
 for l in (60,180,720):
  for sym in bars:
   base=[i for i in pool if i['s']==sym];pick=[]
   for i in base:
    j=idx(i['entry']);k=j+l
    if k>=idx(i['end']) or any(j<=u<=k for s in bars for u in empty[s]):continue
    a,b=test('BTCUSDT',j,k);c,d=test('ETHUSDT',j,k)
    p,q=(b,d) if sym=='BTCUSDT' else (d,b)
    row=dict(分段=g,触发=sym[:3],类型=i['type'],入场=i['entry'],时长=l,BTC毛=a,ETH毛=c,BTC净=b,ETH净=d,本币净=p,对币净=q,本币减对币=p-q,两者亏=p<0 and q<0,只有本币亏=p<0<q)
    r.append(row);pick.append(row)
   if not pick:continue
   stat=dict(分段=g,触发=sym[:3],分钟=l,有效=len(pick),剔除=len(base)-len(pick),都亏=sum(i['两者亏'] for i in pick),仅本币亏=sum(i['只有本币亏'] for i in pick),本币赚=sum(i['本币净']>0 for i in pick),对币赚=sum(i['对币净']>0 for i in pick),跑输=sum(i['本币减对币']<0 for i in pick),本币净均=st.mean(i['本币净'] for i in pick),本币净中位=st.median(i['本币净'] for i in pick),对币净均=st.mean(i['对币净'] for i in pick),对币净中位=st.median(i['对币净'] for i in pick))
   stats.append(stat)
   if g=='carry':print({k:(round(v,3) if type(v)==float else v) for k,v in stat.items()})
export('同刻对照',r);export('同刻汇总',stats)
print('PASS same-time',len(r),len(stats))
