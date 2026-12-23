from pathlib import Path
import csv,datetime as dt,json,statistics,zipfile,os
p=Path(__file__).resolve().parent
os.chdir(p)
A=json.loads(Path('output.json').read_text())
B=json.loads(Path('skip.json').read_text())
def get(c,t):
 return [next(z for z in a if z['period']==t and z['config']['cost']==c and z['config']['rebound']==r) for a,r in [(A,False),(B,False),(A,True)]]
def fmt(ms):return dt.datetime.fromtimestamp(ms/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S') if ms else ''
def isshort(x):return x['s']=='BTCUSDT' and x['side']==-1
def csvfile(n,h,a):
 with open(n+'.csv','w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(h.split('|'));w.writerows(a)
def tab(a,h):return '\n'.join(['|'+h+'|','|'+'---|'*(1+h.count('|'))]+['|'+'|'.join(map(str,row))+'|' for row in a])
L=['原执行','去掉 BTC 空单','反弹后做空']
P={'all':'全期连续','before':'录屏前','during':'录屏月','after':'录屏后'}
table=[];summary=[];trades=[];signals=[]
for c in [1,2]:
 for t,lab in P.items():
  x,y,z=get(c,t)
  if c==1 or t!='all':assert y['trades']==[u for u in z['trades'] if not isshort(u)]
  for n,v in zip(L,[x,y,z]):
   ts=v['trades'];assert len(ts)==v['openN']==sum(v['entryMonths'].values()) and abs(sum(a['net'] for a in ts)-v['pnl'])<1e-7
   assert abs(v['cash']-100-v['pnl'])<1e-7
   for a in ts:
    q=a['side']*a['notional']/a['entry']
    assert abs(q*(a['exit']-a['entry'])+a['fund']-a['fees']-a['net'])<1e-7
    assert a['notional']<=500.000001 and a['s'] in ['BTCUSDT','ETHUSDT'] and (a['why']!='TP' or a['net']>=4)
    trades.append([c,lab,n,fmt(a['bar']),fmt(a['start']),fmt(a['end']),a['s'],a['side'],a['contracts'],a['entry'],a['exit'],a['notional'],a['fees'],a['slip'],a['fund'],a['net'],a['why']])
   summary.append([c,lab,n,fmt(v['lo']),fmt(v['hi']),len(ts),v['w'],100*v['w']/len(ts),v['pnl'],v['pnl']/len(ts),v['cash'],v['bottom'],100*v['dd'],v['bN'],v['bnet'],v['feeTotal'],sum(u['slip'] for u in ts),v['funding'],v['on']*6000000/(v['hi']-v['lo']),v['maxN'],v['blocked'],fmt(v['failedAt']),fmt(v['breach']['t']) if v['breach'] else ''])
   for a in v['attempts']:
    signals.append([c,lab,fmt(a['bar']),fmt(a['armed']),a['v']['close'],a['line'],fmt(a.get('trigger')),fmt(a['done']),a['outcome'],a.get('raw',''),a.get('entry','')])
  table.append([lab,c,*(f"{q['cash']:.2f}" for q in (x,y,z)),z['bN'],f"{z['bnet']:+.2f}",f"{z['dd']:.2%}"])
csvfile('三组复核','费滑倍数|期间|方法|起点|终点不含|交易|净胜|净胜率%|净额U|平均净额U|期末U|最低U|回撤%|BTC空笔数|BTC空净额U|手续费U|滑点U已含在成交均价|资金费净收U|持仓分钟占计划区间%|最大名义U|保证金不足检查数|首次空仓余额低于标准预算|压力中止时刻',summary)
csvfile('三组交易','费滑倍数|期间|方法|信号|入场|退出|合约|方向1为多负1为空|张数|开价|平价|名义U|手续费U|滑点U已含在成交均价|资金净收U|净额U|退出原因',trades)
csvfile('等待明细','费滑倍数|期间|信号时间|开始等待|收盘标记价|反弹线|触线分钟|终止或入场时间|状态|成交分钟开盘|含滑点模拟卖价',signals)
mainrows=[[w[0],w[2],f'{w[6]}/{w[5]}',f'{w[7]:.2f}%',f'{w[9]:.3f}',f'{w[10]:.2f}',f'{w[11]:.2f}',f'{w[12]:.2f}%',f'{w[18]:.2f}%',f'{w[19]:.2f}'] for w in summary if w[1]=='全期连续']
md=f"""# BTC 反弹空能否迁移到两币波段账户
本轮只做离线研究。未使用老师的实际方向、发布时间和挂单价来生成交易。把“等反弹再空”转成可检验的 0.8% 代理规则，实际结果不能当作戊辰的交易成绩。

**判断是继续记录，暂缓上线。** 普通成本等待组期末余额比原执行多 85.55 U。改善的约 74% 来自仅九笔反弹做空，前段没有一次反弹触发成交。双倍成本全期仍亏 2.47 U，最大回撤 83.17%，最低权益 18.55 U。历史样本已见，不能证明将来仍有优势。

## 三组对照
北京时间 2026 年。录屏前为 7 月 1 日到 10 月 28 日，录屏月为 10 月 28 日到 11 月 28 日，录屏后为 11 月 28 日到 12 月 23 日 10 时。未标时间按零时，右端不含。三段各从 100 U 独立空仓起算，不能把三段相加。全期只在 7 月 1 日投入 100 U。
    
{tab(table,'区间|费滑倍数|原执行期末 U|去掉 BTC 空期末 U|等待组期末 U|等待组 BTC 空笔数|等待组 BTC 空净额 U|等待组最大回撤')}

{tab(mainrows,'费滑倍数|方式|净胜/总数|净胜率|每单净额 U|期末 U|最低 U|最大回撤|持仓分钟占比|最高总名义 U')}

## 归因
- 普通成本全期，从原执行改为去掉 BTC 空单，期末多出 22.17 U。原有 30 笔 BTC 空合计亏 19.44 U，其余差异来自其他成交机会。随后恢复 BTC 空信号并等待反弹，期末再多出 63.37 U。后两组其余 98 笔交易逐笔完全相同。
- 普通成本全期等待 32 次，17 次到期，6 次因同一信号柱的 ETH 空单已占用同向名额取消。9 笔成交有 8 笔净正，其中 6 笔主动止盈、2 笔移动保护微利。录屏月和录屏后分别成交 4 笔、5 笔。全账户净胜率 55.14%，7 至 11 月合计多空开仓数逐月为 14、12、14、11、24。未达用户的频率和胜率要求。
- 普通成本反弹组的主动止盈 31 次，最小净额 7.12 U。收益最高的几笔集中于短期，缺少跨市场条件的重复证据。
- 双倍成本下，原执行在 11 月 5 日起不足继续开仓。去掉 BTC 空的全期回放在 11 月 30 日 22:30 触及假设的同分钟不利维持保证金压力线，按模型中止，1.18 U 只是该模型的终值。不能据此认定实际强平。等待组九笔 BTC 空净赚 52.94 U，其他交易也因余额差异改变，不能把三组终值的差异都归给它们。

## 规则与复算
详见本目录的方案。触发条件是已收完的分钟标记价最高值不低于 FXG 信号收盘的 1.008 倍。实际按下一分钟成交价开盘扣不利滑点后模拟市价卖出。保持原 BTC 多和 ETH 双向规则。触发价不保证成交，跳空可能吞掉涨幅。无精确盘口或历史强平过程。基线按单侧手续费 0.05%、滑点 0.06%，双倍两者同乘二，结算费率按原历史记录。FXG 仓位每笔 5 U × 100 倍最多 500 U，按张数步长取整，同币互斥，最长 12 小时，主动止盈须同时达到 2R 和净赚 4 U。

用支持 ES 模块及 findLast 的 Node.js 运行 node rebound.mjs、node skip.mjs，再用 Python 3.11 运行 python -B report.py。默认从脚本目录相对路径 ../../new-chat-2/wave100 读取旧研究资料，也可以在两个 Node 命令后各传入该目录路径。原执行全期普通及双倍交易先与原有 result.json 逐笔核对。为便于传阅，单独复算包包含可直接运行的清洗后行情和脚本。
"""
Path('反弹做空迁移核验.md').write_text(md,encoding='utf8')
source=Path('../../new-chat-2/wave100')
if source.exists():
 with zipfile.ZipFile('反弹做空复算.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for f in ['rules.mjs','rebound.mjs','skip.mjs','report.py','方案.md','反弹做空迁移核验.md','三组复核.csv','三组交易.csv','等待明细.csv']:z.write(f)
  for d in ['marks','tape','prior','aug','inputs','spec']:
   for f in (source/d).glob('*.json'):z.write(f,'data/'+d+'/'+f.name)
  z.write(source/'result.json','data/result.json')
  z.writestr('读取说明.md','解压后在根目录依次运行 node rebound.mjs data、node skip.mjs data、python -B report.py。此处附带压缩前的原 FXG 参考结果供核对。')
 with zipfile.ZipFile('反弹做空复算.zip') as z:assert z.testzip() is None
print('ok',len(summary),len(trades),len(signals))
