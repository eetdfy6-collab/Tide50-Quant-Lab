from shufflecheck import *
import html
def write(file,header,rows):
 with (out/(file+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
  head=header.split('|');w=csv.writer(f);w.writerow(head)
  for z in rows:
   assert len(z)==len(head)
   w.writerow([round(x,8) if isinstance(x,float) else x for x in z])
def f(v):return f'{v:,.2f}' if v!=None else '—'
def u(v):return f'{v:+.2f}' if v!=None else '—'
def pct(v):return f'{v*100:.2f}%' if v!=None else '—'
def tb(h,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>'for x in h.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def times(t):return DT.fromtimestamp(t/1000,zone).strftime('%m-%d %H:%M') if t else ''
def results(L):
 z=info(L);d=account(L);h=info([v for v in L if v['k'] in d['accepted']])
 return [z[k] for k in ('n','W','exp','pnl','fees','slip','fund','amb')]+[h['n'],h['W'],h['pt'],h['T'],h['avg'],d['balance'],d['bottom'],d['dd']*100,d['minutes'],d['overlap'],d['blocked']]
st=[];allx=[];details=[];events=[]
choices=['原中点','平移0.8%','市价','近边','远边']
for h in [6,12,24]:
 for c in [1,2]:
  for style in choices:
   L=batches(S,choice=style,cost=c,hrs=h)
   allx.append([style,h,c,'固定',1,'否']+results(L))
   inc=account(L)['accepted']
   for z in L:
    details.append([style,h,c,z['k'],stamp(z['post']),z['price'],z['target'],z['stop'],stamp(z['u']),stamp(z['v']),z['why'],z.get('nominal'),z['gross'],z['fees'],z['slip'],z['fund'],z['net'],('纳入' if z['k'] in inc else '冲突跳过') if z['u'] else '无成交'])
   if c==1 and h==12:
    q=info(L);a=account(L);b=account(batches(S,choice=style,cost=2))
    st.append([style,q['n'],q['W'],u(q['pnl']),len(inc),f(a['balance']),pct(a['dd']),f(b['balance'])])
for c in [1,2]:
 for m in actions:
  for lag in [1,3]:
   for guard in (False,True):
    L=batches(S,mode=m,cost=c,guard=guard,lag=lag)
    allx.append(['原中点',12,c,m,lag,'是' if guard else '否']+results(L))
write('BTC空单分组','方式|小时|成本倍数|管理|管理延迟分钟|净额门槛|独立触发数|盈利笔数|每份计划净额含未触发U|独立净额和U|手续费U|滑点U|资金净收U|顺序不明数|单账户笔数|单账户净胜|单账户达4U主动止盈|单账户主动止盈总数|单账户平均净额U|期末U|最低权益U|最大回撤百分数|持仓分钟含入退分钟|持仓冲突|资金不足',allx)
write('BTC空单逐份路径','方式|窗口小时|成本倍数|编号|发帖|入场基准|近目标|止损|入场|退出|退出类型|名义U|毛额U|手续费U|滑点U|资金净收U|独立净额U|单账户归属',details)
for c in [1,2]:
 for lag in [1,3]:
  for k,(t,val) in actions['扩展十条'].items():
   base=sim(marks[k],cost=c);new=sim(marks[k],mode='扩展十条',lag=lag,cost=c)
   events.append([k,'价格明确' if k in M1 else '建议先行' if k in M2 else '按上下文' if k in M3 else '归属存疑',marks[k]['symbol']+marks[k]['side'],c,lag,t,val or '保本提示',stamp(new['u']),new['why'],stamp(new['v']),new['rawexit'],base['net'],new['net'],new['net']-base['net'],new['fees'],new['slip'],new['fund']])
write('管理消息逐笔对照','编号|归属|合约|成本倍数|响应分钟|消息时间|更新目标或动作|触价时间|执行退出|退出时间|退出基准|原净额U|调整后净额U|差额U|手续费U|滑点U|资金净收U',events)
perms=shufflecheck()
write('反弹幅度随机打乱检验','时段|口径|计划数|原触发|原净额U|随机中位U|第5百分位|第95百分位|达到原结果的占比',perms)
assert abs(sum(x[13] for x in events[:6])-5.85028)<.001
E=json.loads(Path('exit.json').read_text());skip=json.loads(Path('transfer/skip.json').read_text())
for z in skip:z['skip']=True
def identify(z):
 c=z['config'];return '关闭BTC空' if z.get('skip') else ('等待反弹' if c['rebound'] else '原研究版')+('＋回吐退出' if c['early'] else '')
periods={'all':'全程','before':'录屏前','during':'录屏月','after':'录屏后'}
ind={(identify(z),z['config']['cost'],z['period']):z for z in E+skip}
def run(n,c=1,h='all'):return ind[n,c,h]
names=['原研究版','关闭BTC空','等待反弹','原研究版＋回吐退出','等待反弹＋回吐退出']
for z in E+skip:
 assert abs(z['cash']-100-sum(t['net'] for t in z['trades']))<1e-6
 assert z['openN']==len(z['trades']) and z['pt']==sum(t['why'] in ('EARLY','TP') for t in z['trades'])
 assert not z['pt'] or z['least']>=4
 for t in z['trades']:
  assert t['s'] in ('BTCUSDT','ETHUSDT') and t['margin']<=5.000001 and t['notional']<=500.000001
  assert abs((t['exit']-t['entry'])*t['side']*t['notional']/t['entry']+t['fund']-t['fees']-t['net'])<1e-6
write('两币移植实验','方案|成本倍数|分段|开始|结束不含|开仓|净胜|胜率%|主动止盈|最少净止盈U|期末U|最低权益U|最大回撤%|在场分钟比例%|每笔净额U|BTC空单|BTC空净额U|手续费U|滑点U|资金费U|估算压力线触发',([identify(z),z['config']['cost'],periods[z['period']],times(z['lo']),times(z['hi']),z['openN'],z['w'],100*z['w']/z['openN'],z['pt'],z['least'],z['cash'],z['bottom'],z['dd']*100,z['on']*6000000/(z['hi']-z['lo']),z['pnl']/z['openN'],z['bN'],z['bnet'],z['feeTotal'],sum(x['slip'] for x in z['trades']),z['funding'],bool(z['breach'])] for z in E+skip))
rr=json.loads(Path('rolls.json').read_text())
assert len(rr)==4*2*146
for z in rr:z['scheme']=('等待反弹' if z['rebound'] else '原研究版')+('＋回吐退出' if z['early'] else '')
write('两币首月压力','方案|成本倍数|起跑北京时间|期末U|最低权益U|最大回撤%|开仓|等待后成交|触及压力线',([x['scheme'],x['cost'],times(x['t']),x['cash'],x['low'],100*x['dd'],x['openN'],x['btc'],bool(x['breach'])]for x in rr))
def rolls(n,c):return [v for v in rr if v['cost']==c and v['scheme']==n]
def rollrow(n,c):
 a=rolls(n,c);assert len(a)==146
 return [n,c,sum(z['cash']<100 for z in a),f(median(z['cash'] for z in a)),f(min(z['cash'] for z in a)),f(min(z['low'] for z in a)),pct(max(z['dd'] for z in a))]
def mov(n):
 z=run(n);d=run(n,2)
 return [n,z['openN'],pct(z['w']/z['openN']),z['bN'],u(z['bnet']),f(z['cash']),pct(z['dd']),f(d['cash'])+(' *' if d['breach'] else ''),pct(d['dd'])]
def plot():
 s=['<svg viewBox="0 0 870 285" role="img" aria-label="共用100U账户首月余额按起跑日排列" xmlns="http://www.w3.org/2000/svg">']
 x=lambda i:58+i*5.38
 y=lambda v:244-(v-20)*1.04
 for q in [40,70,100,130,160,190,220]:
  s.append(f'<path d="M50 {y(q)}H845" stroke="{"#65808c" if q==100 else "#dce6e7"}" stroke-dasharray="5 4"/><text x="39" y="{y(q)+5}" text-anchor="end">{q}</text>')
 for n,c,color in [('原研究版',1,'#8a9fae'),('等待反弹＋回吐退出',1,'#00796e'),('等待反弹＋回吐退出',2,'#b64929')]:
  arr=rolls(n,c)
  pts=' '.join(f'{x(i):.1f},{y(z["cash"]):.1f}'for i,z in enumerate(arr))
  s.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.4"/>')
  for i,z in enumerate(arr):
   label=times(z['t'])[:5]
   if n=='原研究版' and (label.endswith('01') or i==145):s.append(f'<text x="{x(i)}" y="271" text-anchor="middle">{label}</text>')
   s.append(f'<circle cx="{x(i)}" cy="{y(z["cash"])}" r="4" fill="{color}" opacity=".04"><title>{label} · {n} · 费用{c}倍 · {f(z["cash"])} U</title></circle>')
 s.append('</svg>');return ''.join(s)
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>戊辰 · 反弹做空和动态止盈复核</title>
<style>*{{box-sizing:border-box}}body{{background:#eef3f4;color:#193b45;margin:0;font:16px/1.78 "Microsoft YaHei",system-ui,sans-serif}}main{{max-width:1100px;background:#fff;padding:3.8% 4.6% 6%;margin:auto}}h1,h2,h3{{line-height:1.36}}h1{{font-size:clamp(26px,4vw,38px);margin:10px 0}}h2{{font-size:22px;margin:30px 0 10px;padding-top:20px;border-top:1px solid #d6e4e3}}h3{{font-size:17px}}a,.top{{color:#006b61}}.top{{font-weight:bold}}aside{{border-left:4px solid #ae4b2a;background:#fff3ec;color:#782d17;padding:15px 18px;margin:20px 0}}p{{margin:10px 0}}.scroll{{overflow:auto;border:1px solid #dbe5e5;border-radius:9px;margin:15px 0}}table{{width:100%;text-align:right;white-space:nowrap;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}}td,th{{padding:9px 11px}}td:first-child,th:first-child{{text-align:left}}th{{background:#184954;color:white}}tbody tr:nth-child(even){{background:#f3f8f8}}tbody tr:hover{{background:#e5f2ef}}small{{display:block;color:#526b73;font-size:14px}}svg{{display:block;min-width:660px;width:100%;font:14px system-ui;fill:#355363}}.legend{{font-size:14px;font-weight:bold;margin:10px}}@media(max-width:680px){{main{{padding:20px 15px}}body{{font-size:15px}}td,th{{padding:8px}}}}</style></head><body><main>
<div class="top">戊辰　/　第二次复核　/　2026 年 12 月 23 日　/　北京时间</div>
<h1>反弹做空有优势吗？临场改价能复制吗？</h1>
<aside><b>结论　先保留反弹等待作为待验证假设。</b> 戊辰的 BTC 空单位置优于本批样本的简单反弹参照。不过按一个账户执行，原中点方案从 100 U 降到 95.94 U。六次临场干预合计改善 5.85 U，主要来自一笔多单。两币系统移植后，双倍成本下仍有接近八成的最大回撤。不切换云端，不投入真实资金。</aside>
<h2>1　同一时间、同一方向，换一套入场位置</h2>
<p>从录屏 85 份初发计划中剔除末条有编辑标记的多单。本项只研究 32 份 BTC 空单。各版本均取同样的发布时间与方向，按 12 小时独立观察。原中点用区间中间价，近边取空单下沿，远边取上沿。另将整套计划平移至发布前一分钟收盘上方 0.8%，或平移至下一可执行分钟的开盘价，保留老师的目标和止损点差。0.8% 来自既有样本的近似值，属于研究假设。</p>
{tb('进场参照|独立触发|净胜|独立净额和 U|单账户笔数|账户期末 U|账户最大回撤|双倍期末 U',st)}
<p>独立观察时，原中点与 0.8% 组恰好是同样 18 份触价，另外 14 份均未触发。原中点净收益高 32.58 U，单独看原中点只赚 1.33 U。价格收益 20.81 U，手续费约 8.93 U，模拟滑点约 10.71 U，净收资金费约 0.16 U，每笔触发平均净赚 0.074 U。以上各计划之间允许重叠，不能把合计当成账户收益。</p>
<p><b>一笔仓位冲突就会改变盈亏方向。</b> 单账户从 100 U 出发，同一时刻只允许一笔 BTC 空单，按触价先后执行。11 月 13 日 B19 已持有，18:11 的 B21 无法同时开仓，少了 5.39 U 的盈利。静态账户实际纳入 17 笔，9 笔净胜，期末 95.94 U，最低 81.63 U。这是假设未立刻执行 B19 的争议保本消息。B19 若先平，结果会变。</p>
{tb('观察期|原中点余额 U|等反弹0.8%余额 U|直接市价余额 U',[[str(h)+' 小时']+[f(account(batches(S,choice=x,hrs=h))['balance']) for x in choices[:3]] for h in (6,12,24)])}
<h3>优势集中在哪一段</h3>
<p>11 月 17 日以前的 20 份计划按原中点独立观察亏 10.20 U，后面 12 份赚 11.52 U。再把每段原报价相对当时价格的偏离幅度在该段随机互换 10,000 次，保留方向、发帖时间和点差。前段有 15.59% 的打乱结果达到原净额，后段为 1.92%。后段较有信号，但只有 7 笔触价。行情相关、分段及参数均已看过，这个占比无法推导未来盈利概率。</p>
<h2>2　跟着改价或保本，收益来自哪里</h2>
<p>下面比较的是原始计划与收到管理消息后退出的差额。两列为每份信号各自估算的净额，含已结算资金费。通知后下一分钟才允许响应。保本按可见开盘价模拟平仓，不直接当成不赚不亏。三笔改目标中 B21、B24 明确调整，B26 为先行止盈建议，另外三笔保本按时间和方向关联，无法取得真实成交回报。</p>
{tb('录屏编号|标的|管理时间|动作或新目标|原净额 U|调整后 U|变化 U',[[t[0],t[2],t[5],t[6],u(t[11]),u(t[12]),u(t[13])] for t in events[:6]])}
<p>三笔缩短目标距离合计多赚 9.80 U，三笔保本提示合计少赚 3.95 U。六笔合计改善 5.85 U，延迟至三分钟后响应为 4.17 U。拿掉 B24 后，另五笔合计少赚 7.63 U。B21 和 B26 提前止盈后的模拟净额低于 4 U，不符合你的主动止盈下限。</p>
<p>在 BTC 空单账户中，应用上述六条里相关的指令后，期末从 95.94 U 降到 88.88 U。若同时把 11 月 13 日 14:49 的保本消息也算在 BTC 空单 B19 上，期末变成 96.93 U。该消息当时涉及两个币，不能确定老师把它用在哪个仓位。其余四条有歧义的归属均在逐笔表单列。</p>
<h3>如果强制净赚至少 4 U 才主动止盈</h3>
<p>额外诊断只对 BTC 空计划进行。开仓时若第一目标按当时费滑估算达不到净 4 U 就跳过，改目标时也做同样检查，保本与止损等风险退出不受此限制。仅保留原价时，12 小时普通成本账户期末 103.74 U，双倍成本 98.70 U。执行较明确的临场动作时，普通成本期末 98.20 U。此组不含项目的 2R 规则，不能当作项目收益。</p>
<h2>3　把反弹等待放进自己的交易程序</h2>
<p>这一项使用项目原有 FXG 信号，和老师录屏没有共用发单记录。2026 年 7 月 1 日至 12 月 23 日 10 时前，BTC 与 ETH 共用 100 U，做多和做空均可，同币互斥。每单初始保证金上限 5 U、100 倍，公开张数步长向下取整。原信号止损距离为 2 倍 ATR 除以价格，限制在 0.8% 到 2%。原主动止盈要求同时达到 2 倍初始风险距离与净赚 4 U，最长持仓 12 小时。</p>
<p><b>等待反弹。</b> 只改变 BTC 做空入场。原信号具备开仓资格后，若 1 小时内已完成的分钟标记最高价触到信号收盘价上方 0.8%，下一分钟开盘尝试成交。其他信号占用名额、反向开仓或超时则取消。没有机械套用录屏点差。<b>回吐退出。</b> 额外探索一项两币双向通用规则。上一分钟最有利标记价已达 1.5 倍初始风险距离，当前开盘回落至该线内且估计净赚至少 4 U 时提前退出。它会放宽原有 2R 条件。两项均是研究设计，戊辰没有公开这样的公式。</p>
{tb('版本|总笔数|合并胜率|BTC空笔数|BTC空净额 U|普通期末 U|最大回撤|双倍期末 U|双倍回撤',[mov(n) for n in names])}
<small>* 双倍成本关闭 BTC 空的版本在 11 月 30 日触及模拟维持保证金压力线，1.18 U 为中止时余额，不能直接视为完整期间收益。</small>
<p>仅等待反弹时，全期普通成本有 32 次进入等待，17 次超时，6 次被 ETH 同向信号占用，最终成交的 9 笔 BTC 空单有 8 笔净赚。7 月至 10 月 28 日前为 0 笔，录屏月 4 笔，11 月 28 日起 5 笔。其余 98 笔与关闭 BTC 空组逐笔一致。226.77 U 之中只有 63.37 U 来自这九笔空单。净胜率 59/107，完整月份依次 14、12、14、11、24 笔，未达到 75% 和每月 40 笔。普通成本 31 次主动止盈最低 7.12 U。</p>
<p>加上回吐退出以后，双倍成本期末 102.28 U，途中权益低至 25.84 U。不能仅靠期末回本判断风险合格。所有数据此前已经参与研究，分段也不是独立样本外。</p>
<h2>4　你最关心的首月本金风险</h2>
{tb('方案|成本倍数|亏损窗口 / 146|期末中位 U|最差期末 U|期间最低 U|最大回撤',[rollrow(n,c) for n in ['原研究版','等待反弹','等待反弹＋回吐退出']for c in [1,2]])}
<div class="scroll"><div class="legend"><span style="color:#667c90">━ 原研究版</span>　<span style="color:#00796e">━ 等待＋回吐</span>　<span style="color:#b64929">━ 等待＋回吐双倍成本</span></div>{plot()}</div>
<small>横轴为各自从 100 U 起跑的日期，纵轴为第 30 天结束余额 U。自 7 月 1 日起到 11 月 23 日，每个北京零点独立重开账户，相邻窗口相交 29 天。不能连乘收益，也不能把亏损窗口占比当成未来风险概率。</small>
<h2>5　核算口径和局限</h2>
<p>录屏时间为 2026 年 10 月 28 日至 11 月 27 日，北京时间。以 OKX 的 USDT 永续成交分钟线判断挂价触及，下一分钟开始，仅 A03 额外等待一分钟补齐计划。已知撤改后不再触发旧单。入场分钟若碰止盈，保守地等后续确认，若止损与目标同时可达则止损优先。BTC 空单主对照没有同分钟不明情形。细分止盈份额、历史盘口、实际挂单队列和教师个人成交均无法验证。</p>
<p>普通成本按手续费每边 0.05%、不利滑点每边 0.06% 演算，双倍两项都翻倍。历史结算费率乘结算前收盘标记价估算资金费。假定全仓位在第一目标平掉。单账户持仓分钟的权益以标记价近似，起止分钟不确定的波动无法完整观察。原系统有维持压力检查，未复刻真实部分强平。行情和合约规格采用本项目的 OKX 历史缓存。</p>
<p><a href="https://www.okx.com/historical-data">OKX 历史行情</a> · <a href="https://www.okx.com/docs-v5/en/">实际结算费率字段</a> · <a href="https://www.okx.com/help/how-to-calculate-the-contract-transaction-fee">合约费用</a> · <a href="https://www.okx.com/help/iii-single-currency-margin-cross-margin-trading">全仓说明</a> · <a href="https://www.okx.com/en-eu/help/how-to-set-up-profit-and-stop-loss-of-contract-transactions">止损执行限制</a></p>
</main></body></html>"""
(out/'戊辰_反弹做空和动态止盈.html').write_text(page,encoding='utf8')
