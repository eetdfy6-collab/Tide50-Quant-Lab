from pathlib import Path
import sys
src=Path('peer/same.py').read_text('utf8')
exec(compile(src[:src.index("r=[];stats=[]")],'peer/same.py','exec'))
details=[];results=[]
for g in ('carry','y23','y24','recent'):
 z=read(out/('out/'+g+'.json' if g in ('carry','recent') else g+'.json'))
 for i in z['trials']:
  t=idx(i['at']);j=t+1;k=j+60;last=idx(i['end'])
  if k>=last or any(j<=u<=k for u in empty['BTCUSDT']):continue
  e=i['edge'];a=i['atr'];c=i['close']
  m=bars['ETHUSDT'][0];peer=m[t-1,3]>m[t-61,3];me=M[t-1,3]>M[t-61,3]
  spread=lambda j:M[j-30:j,1].max()-M[j-30:j,2].min()
  narrow=spread(t-5)<=spread(t-35)
  gross,net=test('BTCUSDT',j,k)
  tpx=V[j,0];entry=tpx*1.0006;goal=(entry*1.0005+4*entry/500)/(.9994*.9995)
  upper=max(hour(jj)[1] for jj in range(t//60*60-1440,t//60*60,60))
  space=entry>=upper or goal<=upper
  w=label(j,last,e,a)
  path=V[j+1:k+1,0];fund=np.zeros(60)
  for l in range(j-j%480+480,k+1,480):fund[l-j-1]=-500/entry*F[l]*M[l-1,3]
  pn=500/entry*(path*.9994*.9995-entry*1.0005)+np.cumsum(fund)
  near(pn[-1],net)
  details.append(dict(样本=g,信号=i['at'],计价=on(j),前高=e,信号收盘=c,站上=c>e,量价='V' in i['arms'],同涨=bool(me and peer),空间=bool(space),压缩=bool(narrow),毛额=gross,净额=net,最高净=float(max(pn)),触标=bool(max(pn)>=4),先碰边界=w))
 for name in ['全部','未站上','已站上','未站上且量价','未站上且同涨','未站上且压缩','未站上且有空间','未站上且三项齐','未站上且四项齐']:
  def keep(r):
   if name=='全部':return True
   if name=='已站上':return r['站上']
   if r['站上']:return False
   if name=='未站上':return True
   if name.endswith('三项齐') or name.endswith('四项齐'):return r['同涨'] and r['空间'] and r['压缩'] and ('三项' in name or r['量价'])
   return r[name.split('且')[1].replace('有空间','空间')]
  b=[r for r in details if r['样本']==g and keep(r)]
  results.append(dict(样本=g,分组=name,数=len(b),盈利=sum(i['净额']>0 for i in b),达标=sum(i['触标'] for i in b),先上=sum(i['先碰边界']=='先上' for i in b),先下=sum(i['先碰边界']=='先下' for i in b),同分钟=sum(i['先碰边界']=='同分钟' for i in b),毛均=st.mean(i['毛额'] for i in b) if b else None,净均=st.mean(i['净额'] for i in b) if b else None,净中位=st.median(i['净额'] for i in b) if b else None))
export('等额试探',details);export('等额试探汇总',results)
print('PASS episodes',len(details),len(results))
