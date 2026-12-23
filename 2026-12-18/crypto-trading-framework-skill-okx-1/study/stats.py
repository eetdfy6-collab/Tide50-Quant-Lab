from pathlib import Path
import json,csv,math,statistics as st,datetime as dt,collections,os,hashlib
import numpy as np
os.chdir(Path(__file__).resolve().parent)
def get(file):return json.loads(Path(file+'.json').read_text(encoding='utf8'))
d=get('snapshot')['state'];data=get('audit');au=data['audit'];bk=data['book']
R=get('results');T=get('replays');G=get('events');keys=['old','edge','base']
title={'old':'5m 假突破','edge':'5m 顺势','base':'15m 确认'}
variants={'ref':'原规则','wait':'次根确认','vol':'放量','rate':'避净付方','cap':'同向 ≤ 2','near':'离边 ≤ 1 ATR','invalid':'结构失效','wide':'止损 ×1.25','target':'止盈 2.5R','delta':'小时主动量同向','oi':'小时增仓'}
def stamp(t):return dt.datetime.fromtimestamp(t/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%m-%d %H:%M:%S')
def csvout(name,headers,rows):
 with open('../report/'+name+'.csv','w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(headers);w.writerows(rows)
def sel(k,v='ref',c=1,seg=(3,4),records=R):
 return [r for r in records if r['key']==k and r['variant']==v and r['cost']==c and r['seg'] in seg]
def metric(k,v='ref',c=1,seg=(3,4)):
 a=sel(k,v,c,seg);n=sum(r['n'] for r in a);w=sum(r['w'] for r in a);p=sum(r['pnl'] for r in a)
 return dict(n=n,w=w,p=p,avg=p/n if n else None,wr=w*100/n if n else None,dd=max(r['dd'] for r in a),exp=st.mean(r['exposure'] for r in a),legs=st.mean(r['meanlegs'] for r in a),peak=max(r['peak'] for r in a),cluster=st.mean(r['cluster'] for r in a),gross=sum(r['gross'] for r in a),fees=sum(r['fees'] for r in a),slip=sum(r['slip'] for r in a),fund=sum(r['funding'] for r in a))
def trades(k,v='ref',c=1,seg=(3,4)):return sel(k,v,c,seg,T)
def boot(k,v):
 a=np.array([r['days'] for r in sel(k,v)])-np.array([r['days'] for r in sel(k)])
 rng=np.random.default_rng(1218);res=a.ravel()[rng.integers(0,30,(10000,30))].mean(axis=1)
 return a.mean(),*np.percentile(res,[2.5,97.5])
def matched(k,v):
 tag=lambda r:(r['seg'],r['s'],r['origin'],r['side'])
 a={tag(r):r for r in trades(k)};b={tag(r):r for r in trades(k,v)}
 keep=a.keys()&b.keys();lost=[a[j] for j in a.keys()-b.keys()]
 return [len(keep),len(lost),sum(x['net']>0 for x in lost),sum(x['net'] for x in lost),len(b)-len(keep),sum(b[j]['net']-a[j]['net'] for j in keep)]
if __name__=='__main__':
 for k in keys:
  print(k)
  for v in variants:
   u=metric(k,v); print(v,u['n'],*[round(x or 0,3) for x in (u['p'],u['avg'],u['dd'],metric(k,v,2)['p'],metric(k,v,1,[3])['p'],metric(k,v,1,[4])['p'])])
  print('wait',matched(k,'wait'),boot(k,'wait'))
  print('exit',collections.Counter(t['reason'] for t in trades(k)))
 print('trade count',len(T),'events',len(G))
