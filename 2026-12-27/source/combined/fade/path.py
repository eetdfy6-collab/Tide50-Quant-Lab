from pathlib import Path
import sys
p=Path('fade/audit.py').read_text('utf8')
exec(compile(p[:p.index('records=[];')],'fade/audit.py','exec'))
def load(n):
 with (out/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
years=['y23','y24','y25','y26']
a={i['signal']:i for i in load('原单对照') if i['n']=='U' and i['g'] in years and i['可判']=='1'}
d=[]
for i in load('交易'):
 if i['n']!='U' or i['g'] not in years or i['type']!='fast' or i['signal'] not in a:continue
 r=a[i['signal']];t=idx(i['signal']);j=t+6;k=t+180;u=idx(i['exit'])
 assert u>j and k<idx(i['end'])
 x=em[j:k,3];edge=float(r['edge']);c=float(r['c']);z=em[k,0];px=em[j,0]
 near(float(r['后续跌幅']),100*(1-z/px))
 stop=float(i['stop'])
 def first_cross(b):
  hits=np.where(b)[0];return on(j+int(hits[0])) if len(hits) else ''
 rec=dict(段=i['g'],信号=i['signal'],入场=i['entry'],退出=i['exit'],原因=i['why'],原净额=float(i['net']),原等额=float(i['fixed']),状态='回升' if min(em[t+4,3],px)>=c else '续跌' if max(em[t+4,3],px)<c else '分歧',预警=r['A'],六分标记=px,三小时标记=z,后续='跌' if z<px else '涨' if z>px else '平',三小时内已退出=int(u<=k),原止损=stop,最高标记=em[j:k,1].max(),最低标记=em[j:k,2].min(),首次触及初止损=first_cross(em[j:k,1]>=stop),首次收回前低=first_cross(x>=edge),回升分钟=int((x>=edge).sum()),延至三小时净额=calc({**i,'q':float(i['q']),'entryPrice':float(i['entryPrice'])},k),六分后空净额=float(r['后续空净额']))
 d.append(rec)
assert len(d)==69 and len(set(i['信号']for i in d))==69
def agg(g,tag,rows):
 return dict(段=g,状态=tag,可判=len(rows),后续下跌=sum(i['后续']=='跌' for i in rows),原本盈利=sum(i['原净额']>0 for i in rows),原止损=sum(i['原因']=='止损' for i in rows),折算均额=st.mean(i['原等额'] for i in rows),六分后空均=st.mean(i['六分后空净额']for i in rows))
table=[]
for g in years+['四段']:
 for stt in ['回升','续跌','分歧','全部']:
  rows=[i for i in d if (g=='四段' or i['段']==g) and (stt=='全部' or i['状态']==stt)]
  if rows:table.append(agg(g,stt,rows))
export('方向与退出',d);export('早期回升分年',table)
for b in ('跌','涨','平'):
 v=[i for i in d if i['后续']==b];bad=[i for i in v if i['原净额']<0]
 print(b,len(v),'Favorable after costs',sum(i['六分后空净额']>0 for i in v),'Loss',len(bad),'reasons',Counter(i['原因']for i in bad),'out by 180',sum(i['三小时内已退出']for i in bad),'net positive at 180',sum(i['延至三小时净额']>0 for i in bad))
print('PASS paths',len(d),len(table))
