from pathlib import Path
import json,statistics,datetime,os,csv,zipfile
p=Path(__file__).resolve().parent
os.chdir(p)
D=json.loads(Path('result.json').read_text())
data=D;r=D['roll'];records=D['records']
assert D['pairs']==['BTCUSDT','ETHUSDT']
def stamp(t):
 return datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S') if t else ''
def group(z):return [q for q in r if z['config']==q['config']]
spec={z['instId'].split('-')[0]+'USDT':z for z in json.loads(Path('spec/okx_public.json').read_text(encoding='utf-8-sig'))['instruments']['data']}
rates={};zero={};start=data['from'];aug=start+31*86400000;sep=aug+31*86400000;cut=sep+30*86400000;deals={}
for s in D['pairs']:
 name=s[:-4]
 a=json.loads(Path('inputs/sep-'+name+'.json').read_text());b=json.loads(Path('inputs/main-'+name+'.json').read_text())
 m=json.loads(Path('marks/'+name+'.json').read_text());tape=json.loads(Path('tape/'+name+'.json').read_text())
 m['m']+=json.loads(Path('aug/'+name+'-marks.json').read_text())['m'][480:]
 az=json.loads(Path('aug/'+name+'-tape.json').read_text());tape['deals']+=az['deals'][480:];tape['f']+=[u for u in az['f'] if u[0]>=aug]
 raw=m['m']+a['m'][480:]+b['m']; dates=tape['f']+[u for u in a['f'] if u[0]>=sep]+b['f']
 assert all(z[0]-u[0]==28800000 for u,z in zip(dates,dates[1:]))
 rates[s]={t:rv*raw[(t-start)//60000+479][3] for t,rv in dates if t>=start}
 deals[s]=tape['deals'][480:]+a['deals'][480:]+[u[1:] for u in json.loads(Path('prior/'+name+'.json').read_text())]
 zero[s]={start+i*60000 for i,u in enumerate(deals[s]) if not u[4]}
 assert len(deals[s])==(data['to']-start)//60000
def near(u,v):assert abs(u-v)<0.000001, (u,v)
def audit(z):
 ts=z['trades'];fee=.0005*z['config'].get('cost',1); sl=.0006*z['config'].get('cost',1)
 assert len(ts)==z['openN'] and sum(t['net']>0 for t in ts)==z['w']
 assert z['pt']==sum(t['why']=='TP' for t in ts)
 near(sum(t['net'] for t in ts)+100,z['cash'])
 near(sum(t['fees'] for t in ts),z['feeTotal']);near(sum(t['fund'] for t in ts),z['funding'])
 held={};seen=set()
 for t in sorted(ts,key=lambda t:t['start']):
  s=t['s'];d=t['side'];f=spec[s];q=t['contracts']*float(f['ctVal'])*float(f['ctMult'])*d
  assert t['contracts']+1e-9>=float(f['minSz']) and t['contracts']<=float(f['maxMktSz'])
  near(t['contracts']/float(f['lotSz']),round(t['contracts']/float(f['lotSz'])))
  u=t['start'];v=t['end'];assert z['lo']<t['bar']<u<=v<=z['hi'] and 60000*z['config'].get('delay',1)<=u-t['bar']<300000
  if 'entryType' in z['config']:assert t['type']==z['config']['entryType']
  assert v-u<=z['config'].get('hrs',12)*3600000
  assert u not in zero[s] and ((v-int(v==z['hi']))//60000)*60000 not in zero[s]
  assert (t['bar'],d) not in seen;seen.add((t['bar'],d))
  held={k:j for k,j in held.items() if j>u};assert s not in held;held[s]=v
  assert len(held)<=z['config'].get('cap',5)
  near(abs(q)*t['entry'],t['notional']);assert t['margin']<=5.000001
  near(t['margin']*z['config'].get('lever',30),t['notional'])
  fds=sum(-q*r for k,r in rates[s].items() if u<k<=v and k<z['hi'])
  near(t['fund'],fds);near(t['fees'],abs(q)*(t['entry']+t['exit'])*fee)
  near(t['slip'],abs(q)*sl*(t['entry']/(1+sl*d)+t['exit']/(1-sl*d)))
  near(t['net'],q*(t['exit']-t['entry'])+fds-t['fees'])
  if t['why']=='TP':assert t['net']>=4
assert sum(z['zeroHit'] for z in r+records)==0
assert not any(z['breach'] for z in r+records)
assert all(z['minHead']>0 for z in r+records)
for z in records:
 audit(z)
 assert z['config']['lever'] in [30,100] and z['used']<=2
 if z['term'] in ('Sep','Nov'):
  fast=next(t for t in group(z) if t['lo']==z['lo'])
  for k in ['bottom','cash','dd','w','openN']:near(z[k],fast[k])
 for tr in z['trades']:
  f=spec[tr['s']];c=tr['contracts']
  assert tr['s'] in D['pairs'] and (c+float(f['lotSz']))*float(f['ctVal'])*float(f['ctMult'])*tr['entry']>5*z['config']['lever']-1e-6
for z in r:assert z['hi']-z['lo']==30*86400000 and z['bottom']<=z['cash']+1e-7
assert len(r)==146*8 and len(records)==8*7
def write(file,head,rows):
 with Path(file+'.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(head.split('|'))
  for q in rows:
   assert len(q)==len(head.split('|'))
   w.writerow([round(v,8) if isinstance(v,float) else v for v in q])
def meta(z):
 c=z['config'];return [c['lever'],c['hrs'],c['cost'],stamp(z['lo']),stamp(z['hi'])]
key='杠杆倍数|持仓上限小时|成本倍率|起点北京时间|终点不含'
write('各期及滚动',key+'|区间|交易数|净胜数|净胜率%|净额U|期末U|最低权益U|最大回撤%|手续费U|资金净收U|主动止盈次数|最低主动止盈U|最大名义敞口U|最低维持余量估值U|保证金不足检查次数|空仓低于预算时间',(meta(z)+[z.get('term','30天'),z['openN'],z['w'],z['w']*100/z['openN'] if z['openN'] else None,z['pnl'],z['cash'],z['bottom'],z['dd']*100,z['feeTotal'],z['funding'],z['pt'],z['least'],z['maxN'],z['minHead'],z['blocked'],stamp(z['failedAt'])] for z in records+r))
write('逐笔交易',key+'|区间|方向|品种|信号|模拟入场|模拟退出|张数|持仓名义U|初始保证金U|开仓价含滑点|平仓价含滑点|已含滑点U|手续费U|资金净收U|净额U|退出原因',(meta(z)+[z['term'],'多' if t['side']>0 else '空',t['s'],stamp(t['bar']),stamp(t['start']),stamp(t['end']),t['contracts'],t['notional'],t['margin'],t['entry'],t['exit'],t['slip'],t['fees'],t['fund'],t['net'],t['why']] for z in records for t in z['trades']))
page=['# BTC 与 ETH 两币波段 100 倍模拟复核','',
'默认只开 BTC、ETH 两个 USDT 永续合约。多空共用一个 100 U 模拟账户。每次下单以 5 U 初始保证金乘 100 倍为 500 U 名义预算，按公开张数步长向下取整。每币同一时刻最多一个方向，合计最多两仓。30 倍仅作同币池的历史对照。沿用本地波段研究版 FXG 信号与净 4 U、两倍初始风险距离的双重主动止盈约束，未加入老师录屏的下单逻辑。','',
'北京时间 2026 年 7 月 1 日至 12 月 23 日 10 时前，一次投入 100 U，中途不重置。下表的最差 30 天则采用不同的 100 U 空仓账户，从每个北京零点单独开跑。','',
'|杠杆|最长持仓|成本倍数|净胜 / 笔数|净胜率|连续期末 U|连续最低 U|最大回撤|最差 30 天期末 U|30 天窗口最低 U|亏损窗口 / 146|',
'|---|---|---|---|---|---|---|---|---|---|---|']
for z in records:
 if z['term']!='full':continue
 c=z['config'];g=group(z)
 page.append(f"|{c['lever']}|{c['hrs']}小时|{c['cost']}|{z['w']} / {z['openN']}|{z['w']/z['openN']:.2%}|{z['cash']:.2f}|{z['bottom']:.2f}|{z['dd']:.2%}|{min(x['cash'] for x in g):.2f}|{min(x['bottom'] for x in g):.2f}|{sum(x['cash']<100 for x in g)} / 146|")
z=records[0];q=next(x for x in records if x['term']=='full' and x['config']['lever']==100 and x['config']['hrs']==12 and x['config']['cost']==2)
page+=['','## 主要风险','',
f"100 倍、12 小时的普通成本版本在 7 至 11 月依次开仓 16、13、15、11、32 笔，全都低于每月 40 笔，12 月不足整月。全程主动止盈 {z['pt']} 笔，最小一笔 {z['least']:.4f} U。回撤较大，成本翻倍后从 {stamp(q['failedAt'])} 起，空仓余额仅剩 {q['cash']:.2f} U，后续出现 {q['blocked']} 次保证金不足检查，未发生进一步成交。检查次数会包含同一信号的多次重试。其余场景的每日窗口大量重叠，不能换算未来概率。",'',
'基准单边手续费 0.05%，不利滑点 0.06%，另测两项翻倍。采用实际历史资金费率和前一分钟收盘标记价估算结算，成交价含滑点。假定信号后延迟 1 分钟起尝试，标记价触发，分钟内触及止损按触发价格与当分钟成交开盘、标记开盘之比估价。分钟内实际波动顺序、跳价、交易所强平处置与用户个人交易费均无法还原。','',
'在模拟开仓前核对可用保证金。权益扣除各仓第一档维持保证金率与估算平仓费后的余量一旦非正，则停止该次回放。检查时点包括分钟开盘、仓位调整后以及收盘；额外检查同分钟各仓同时不利波动至止损线以内的假设情景。本轮没有在上述检查点触及该压力线，但部分情景的现金已不足继续按原金额建仓。无真实强平价、困境平仓或零亏损保证，未使用真实资产。','',
'行情和合约档位来自此前已保存的 [OKX 公开历史行情](https://www.okx.com/historical-data)、[公开档位](https://www.okx.com/docs-v5/en/#public-data-rest-api-get-position-tiers)。当前快照只作近似，历史各日的档位或有差别。参见 [OKX 全仓风险说明](https://www.okx.com/help/iii-single-currency-margin-cross-margin-trading)。','',
'## 离线复算','',
'在本目录运行以下命令，需支持 ES 模块和 Array.findLast 的 Node.js 及 Python 3.10 以上。所有行情已经内置，脚本不访问交易接口。会覆盖本目录同名复算结果。','',
'```','node run.mjs','python -B report.py','```','',
f"共核对 {len(records)} 次分期与连续回放、{len(r)} 个滚动窗口，以及重复情景中的 {sum(x['openN'] for x in records)} 条交易记录。各期及滚动.csv 中 full 是连续回放，recent 是截至样本末尾的 30 天，Jul 至 Nov 为独立月份。叠加这些收益会重复统计。"]
Path('两币波段100倍复核.md').write_text('\n'.join(page).replace('；','。'),encoding='utf8')
with zipfile.ZipFile('两币波段100倍复算.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as out:
 for f in ['run.mjs','rules.mjs','report.py','两币波段100倍复核.md','各期及滚动.csv','逐笔交易.csv']:out.write(f)
 for k in ['marks','inputs','prior','spec','tape','aug']:
  for f in Path(k).glob('*.json'):out.write(f)
with zipfile.ZipFile('两币波段100倍复算.zip') as z:assert z.testzip() is None
print('verified',len(records),len(r),sum(z['openN'] for z in records),sum(map(len,zero.values())))
