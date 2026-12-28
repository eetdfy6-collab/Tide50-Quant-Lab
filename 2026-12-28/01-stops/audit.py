from pathlib import Path
import json,csv,math,statistics,datetime as dt
p=Path(__file__).resolve().parent
read=lambda f:json.loads((p/f).read_bytes())
r=read('replay.json');sn=read('inputs/ledger.json');l=sn['ledger'];assert len(l)==4 and sn['closed']==2 and not sn['gaps']
cn=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
M=60000;H=60*M;Q=15*M
raw={s:read('inputs/'+s+'.json') for s in ['BTC','ETH']};h={s:dict(a['hour'])for s,a in raw.items()}
def eq(a,b,tol=.0000001):assert math.isclose(a,b,rel_tol=0,abs_tol=tol),(a,b)
def out(f,rows):
 with (p/f).open('w',encoding='utf-8-sig',newline='')as fp:
  wr=csv.DictWriter(fp,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
checks=[];cost=[];days=[];pnl=0;hours=0
for o,z in zip(l[::2],l[1::2]):
 s=o['s'][:3];sig=o['signal'];edge=o['edge'];a=raw[s];d=1 if o['q']>0 else -1;q=o['q'];price=o['fill'];stop=o['stop'];sell=z['fill'];u=o['t']//M*M;end=z['t']//M*M
 m={a['start']+i*M:t for i,t in enumerate(a['m'])};x={a['start']+i*M:t for i,t in enumerate(a['deals'])};assert len(x)==len(m)==7103
 assert o['q']==z['q'] and z['reason']=='止损' and z['proxy']==False and o['t']>sig and o['margin']<=.05*o['eqBefore']
 for i in range(a['start'],a['end'],M):
  for k in (m[i],x[i]):assert k[2]<=min(k[0],k[3])<=max(k[0],k[3])<=k[1]
 entry=price/(1+d*.0006);ref=sell/(1-d*.0006)
 for t,k in [(u,entry),(end,ref)]:assert x[t][2]-1e-6<=k<=x[t][1]+1e-6
 eq(o['fee'],abs(q)*price*.0005);eq(z['fee'],abs(q)*sell*.0005)
 fees=o['fee']+z['fee'];net=q*(sell-price)-fees+z['fund'];eq(net,z['net']);pnl+=net;hours+=(z['t']-o['t'])/H
 seg=[q*(stop-price),q*(ref-stop),q*(sell-ref),-fees,z['fund']];eq(sum(seg),net)
 missed=[t for t in range(u+M,end,M) if (m[t][2 if d>0 else 1]-stop)*d<=0];assert missed[0]==end-M
 cost.append(dict(合约=s,开仓时间=cn(o['t']),平仓时间=cn(z['t']),带方向数量=q,入场成交价=price,初始保证金=o['margin'],止损线=stop,触及止损的分钟=cn(end-M),触及分钟标记最高=m[end-M][1],触及分钟标记最低=m[end-M][2],退出参考成交价=round(ref,6),退出模拟成交价=sell,入场成交到止损线=seg[0],止损线到退出参考价=seg[1],退出模拟滑点=seg[2],开平手续费=seg[3],资金收付=seg[4],净盈亏U=net,相对开仓权益百分比=net/o['eqBefore']*100))
 t0=sig//H*H;changes=[100*(h[k][t0-H][3]/h[k][t0-97*H][3]-1) for k in ('BTC','ETH')]; amps=[]
 for j in (96,72,48,24):
  a1=[h[s][t0-i*H]for i in range(j,j-24,-1)];amps.append((max(i[1]for i in a1)-min(i[2]for i in a1))/a1[0][0]);assert t0<=sig<o['t']
 cur=amps[-1];med=statistics.median(amps[:-1]);data=next(t for t in r['signals']if t['bar']==cn(sig)and t['s']==o['s']);eq(data['section']['current'],cur);eq(data['section']['median'],med);eq(data['edge'],edge);eq(data['er'],o['er']);assert min(changes)>0 and cur<med
 back=next(i+M for i in range(sig,end,M) if (m[i][3]-edge)*d<0)
 if d<0:
  assert back<u;level=data['close']*1.008
  assert next(t+M for t in range(sig+M,u,M)if m[t][1]>=level)==u
  assert all(m[t-M][3]>edge for t in range(sig+Q,u,Q));assert not r['decisions'][0]['yes']
 else:
  assert back>u and [v['reason']for v in r['delays']]==['watch','watch','expired'];level=max(m[t][1] for t in range(sig-Q,sig,M));eq(level,1601.61)
  for n,it in enumerate(r['delays']):
   assert it['at']==sig+(6+n*5)*M;cl=m[it['at']-2*M][3];eq(cl,it['close']);assert edge<cl<=level
 earliest_failure=next(i+Q for i in range(sig,end-Q,Q)if (m[i+Q-M][3]-edge)*d<0)
 before=max(t for t,_ in sn['curve']if t<z['t']);prev=dict(sn['curve'])[before];mark=price+(prev-o['eqBefore']+o['fee']-z['fund'])/q;assert d*(mark-stop)>0
 print(s,'before exit',cn(before),round(mark,5),'raw fills',entry,ref,'first failures',cn(back),cn(earliest_failure),'cost',seg)
 checks.append(dict(合约=s,初始信号=cn(o['setup']),确认=cn(sig),前沿价=edge,策略观察价=level,首次分钟收回或跌回=cn(back),首次15分钟收回或跌回=cn(earliest_failure),BTC过去96小时涨幅百分比=changes[0],ETH过去96小时涨幅百分比=changes[1],本币24小时振幅百分比=100*cur,对照中位百分比=100*med,方向是否通过=('是' if d>0 else '否'),振幅是否通过='否',LG首个拦截原因='反向且振幅不足'if d<0 else '回踩后突破未确认',上次采样=cn(before),上次采样推算标记价=mark))
 for t in range(sig-15*M,end+M,M):
  days.append(dict(合约=s,分钟起点=cn(t),标记开=m[t][0],标记高=m[t][1],标记低=m[t][2],标记收=m[t][3],合约开=x[t][0],合约高=x[t][1],合约低=x[t][2],合约收=x[t][3],合约成交张数=x[t][4]))
assert r['checked']==412 and len(r['cloudProxy']['ledger'])==4
for z,o in zip(r['cloudProxy']['ledger'][::2],l[::2]):
 for k in ['signal','setup','s','reason','edge','action']:assert z[k]==o[k],k
 assert z['t']==o['t']//M*M
for k in ('LG','envOnly'):assert not r[k]['ledger'] and r[k]['eq']==100
peak=0;dd=0
for t,v in sn['curve']:peak=max(peak,v);dd=max(dd,1-v/peak)
eq(dd,sn['dd']);eq(100+pnl,sn['eq']);out('损益拆分.csv',cost);out('信号复核.csv',checks);out('逐分钟复盘.csv',days)
print('PASS',sn['eq'],'average',pnl/2,'drawdown',dd,'exposure pct',100*hours*H/(sn['last']-sn['start']))

