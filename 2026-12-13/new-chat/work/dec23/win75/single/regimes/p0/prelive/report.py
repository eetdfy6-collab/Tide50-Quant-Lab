from audit import *
names={'standard':'30倍 5仓','double':'30倍 5仓 · 双倍成本','single':'30倍 1仓','single2':'30倍 1仓 · 双倍成本','reduced':'15倍 2仓','reduced2':'15倍 2仓 · 双倍成本','badfill':'30倍 5仓 · 双倍成本与不利成交','mark':'30倍 5仓 · 标记价对照','side':'每方向最多1仓','side2':'每方向最多1仓 · 双倍成本','budget':'按权益缩仓','budget2':'按权益缩仓 · 双倍成本'}
kind={'FXG':'原波段','PULL':'顺势回调','SWEEP':'扫高低反转','LEVEL':'前方空间过滤','RANK':'多币排序','MIX':'趋势与反转切换'}
terms={'Sep':'9月早期留出','Oct':'10月','Nov':'11月','full':'全程连续','main':'10月起连续','last':'最近30天','worst':'最差期末的30天'}
exits={'SL':'初始止损','SL_TOUCH':'分钟内初始止损','MOVE':'移动保护','MOVE_TOUCH':'分钟内移动保护','TURN':'小时方向反转','TP':'主动止盈','TIME':'持有到期','END':'测试结束结算'}
def write(name,header,rows):
 with Path(name+'.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(header.split('|'))
  for row in rows:
   assert len(row)==len(header.split('|'))
   w.writerow([round(v,9) if isinstance(v,float) else v for v in row])
def results(z):
 return [z['id'],z['cfg'],names[z['cfg']],terms.get(z.get('term'),'30天'),dt(z['lo']),dt(z['hi']),z['openN'],z['w'],100*z['w']/z['openN'] if z['openN'] else None,z['pt'],z['least'],z['cash'],z['pnl'],z['bottom'],dt(z['lowAt']),100*z['dd'],z['feeTotal'],z['funding'],z['used'],z['maxN'],z['maxDirectional'],z['on']*6000000/(z['hi']-z['lo']),z['minFree'],z['minHead'],z['shock'],dt(z['shockAt']),dt(z['failedAt']),z['blocked']]
head='策略|配置代号|配置|区间|开始北京时间|结束不含|交易数|净胜数|净胜率百分数|主动止盈次数|最小主动止盈U|期末U|净额U|最低权益U|最低点时间|最大回撤百分数|手续费U|资金净收U|最多同时仓位|最大总名义额U|最大同向净敞口绝对值U|在场分钟占比百分数|最小可用保证金估值U|最小维持余量估值U|假设同涨或同跌10%后最差余额估值U|压力测试时点|首次空仓低于标准预算时间|保证金不足检查次数'
write('逐日起跑30天',head,map(results,r))
write('分期与连续回放',head+'|滑点U已计入成交价|单笔平均净额U', (results(z)+[sum(t['slip'] for t in z['trades']),z['pnl']/z['openN'] if z['openN'] else None] for z in records))
write('逐笔交易','策略|配置代号|区间|区间起始|合约|方向|信号时间|模拟开仓|模拟平仓|张数|开仓名义U|初始保证金估值U|含滑点开价|含滑点平价|退出原因|费用前价格盈亏U|手续费U|滑点U已含在价格中|资金净收U|净额U',([z['id'],z['cfg'],terms[z['term']],dt(z['lo']),t['s'],'多' if t['side']==1 else '空',dt(t['bar']),dt(t['start']),dt(t['end']),t['contracts'],t['notional'],t['margin'],t['entry'],t['exit'],exits[t['why']],t['net']+t['fees']+t['slip']-t['fund'],t['fees'],t['slip'],t['fund'],t['net']] for z in records for t in z['trades']))
def f(x):return f'{x:.2f}'
def pct(x):return f'{x*100:.2f}%'
def tab(head,rows):
 return '<div class="wrap"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def first(cfg):
 g=group(cfg=cfg);lo=min(g,key=lambda x:x['bottom']);e=min(g,key=lambda x:x['cash'])
 return [names[cfg],date(e['lo']),f(e['cash']),date(lo['lo']),f(lo['bottom']),pct(max(z['dd'] for z in g)),str(sum(z['cash']<100 for z in g))+' / 84',str(sum(z['bottom']<80 for z in g))]
def cont(id,cfg='standard',term='full'):
 z=rec(id,cfg,term);label=terms[term] if term!='full' else names[cfg]
 return [label,z['openN'],str(z['w'])+' / '+str(z['openN']),pct(z['w']/z['openN']),f(z['pnl']),f(z['cash']),f(z['bottom']),pct(z['dd']),z['pt']]
def trial(i):
 z=rec(i);b=rec(i,'double')
 return [i+' '+kind[i],z['openN'],pct(z['w']/z['openN']),'/'.join(str(z['entryMonths']['2026-'+k]) for k in ['09','10','11']),f(z['pnl']),pct(z['dd']),f(b['pnl']),f(min(t['cash'] for t in group(i,'double')))]
base=rec();trades=base['trades']
def chart():
 svg=['<svg role="img" aria-label="首月期末余额随起跑日期变化" viewBox="0 0 810 270" width="100%" xmlns="http://www.w3.org/2000/svg">']
 coord=lambda v:230-(v-50)*2.08
 for val in [60,80,100,120,140,150]:
  y=coord(val)
  svg.append(f'<text x="38" y="{y+5}" text-anchor="end">{val}</text><path d="M49 {y}H790" stroke="{"#7d929d" if val==100 else "#dce4e6"}" stroke-dasharray="5 3"/>')
 for cfg,color in [('standard','#006b67'),('double','#b44521'),('reduced2','#5269bc')]:
  g=group(cfg=cfg)
  pts=' '.join(f'{50+740*i/83:.1f},{coord(z["cash"]):.2f}' for i,z in enumerate(g))
  svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.6"/>')
  for i,z in enumerate(g):
   xx=50+740*i/83
   if cfg=='standard' and i in [0,14,30,44,61,72,83]:svg.append(f'<text x="{xx-6}" y="253" text-anchor="middle">{date(z["lo"])}</text>')
   svg.append(f'<circle cx="{xx}" cy="{coord(z["cash"])}" r="3.6" fill="{color}" opacity=".05"><title>{date(z["lo"])} · {names[cfg]} · {f(z["cash"])} U</title></circle>')
 return ''.join(svg)+'</svg>'
heading='区间或配置|开仓|净胜笔数|净胜率|净盈亏 U|期末 U|最低 U|最大回撤|主动止盈'
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>100 U 多空共用账户 · 首月风险复核</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f0f4f4;color:#183541;line-height:1.72;font:16px/1.77 'Microsoft YaHei',system-ui,sans-serif}}main{{max-width:1110px;margin:auto;background:white;padding:4% 5% 6%}}h1,h2,h3,b{{line-height:1.36;color:#0c3640}}h1{{font-size:clamp(27px,4.6vw,43px);margin:14px 0}}h2{{margin:36px 0 13px;border-top:1px solid #d8e4e4;padding-top:21px;font-size:23px}}h3{{font-size:18px;margin:22px 0 4px}}p{{margin:9px 0}}a{{color:#006962}}.eyebrow{{color:#126656;letter-spacing:1px;font-weight:700}}.warning{{border-left:5px solid #b44521;background:#fff3ec;padding:14px 18px;margin:20px 0;color:#742b12}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.cards div{{padding:14px 16px;background:#eef7f6;border-radius:8px}}.cards b{{display:block;font-size:30px;color:#006b67}}small,.note{{display:block;font-size:14px;color:#526974}}.wrap{{overflow:auto;margin:15px 0;border:1px solid #dde7e8;border-radius:7px}}table{{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}}td,th{{padding:9px 11px;text-align:right}}th{{background:#164651;color:white}}td:first-child,th:first-child{{text-align:left}}tbody tr:nth-child(even){{background:#f3f7f7}}tbody tr:hover{{background:#e1f1ee}}svg text{{font:14px system-ui;fill:#425965}}svg{{min-width:580px;display:block}}.leg{{font-size:14px;margin:10px}}li{{margin:6px 0}}@media(max-width:660px){{main{{padding:22px 15px}}.cards{{grid-template-columns:1fr}}.cards div{{padding:10px 14px}}.cards b{{display:inline;font-size:22px;margin-right:10px}}body{{font-size:15px}}table{{font-size:13px}}td,th{{padding:7px}}}}@media print{{main{{padding:0}}h2,h3{{break-after:avoid}}tr,.wrap{{break-inside:avoid}}.wrap{{overflow:visible}}td,th{{font-size:10px;padding:4px}}body{{font-size:12px}}}}
</style></head><body><main>
<div class="eyebrow">OKX 永续合约研究　/　2026 年 12 月 23 日　/　离线模拟</div>
<h1>100 U 多空共用账户，首月能承受多大亏损？</h1>
<p>研究范围为北京时间 2026 年 9 月 1 日 00:00 至 12 月 23 日 10:00，右端不含。使用 BTC、ETH、BNB、SOL、XRP 的 USDT 永续合约。FXG 指上一轮的研究基线，模拟同一钱包，未读取实盘资产。云端两户和 BTC 网格不合并入账。</p>
<div class="warning"><b>结论　暂缓实盘。</b> 原波段在测试到的首月没有亏光，最差起点一个月亏了 28.96 U。连续交易曾跌到 51.81 U，双倍成本时曾跌到 21.72 U。最严重的风险来自多币同方向集中持仓、连续止损和执行成本。历史最低余额不构成保底金额。</div>
<div class="cards"><div><b>71.04 U</b>最差首月期末</div><div><b>69.55 U</b>首月最低观测权益</div><div><b>50.28%</b>连续全期净胜率</div></div>
<h2>01　从不同日期拿 100 U 开始</h2>
<p>从 9 月 1 日至 11 月 23 日，每天北京时间零点独立开一个空仓账户。每个账户跑满 30 天，不补钱，期末按当时成交 K 线收盘模拟平仓并扣费。84 个起点中包含 29 个跨过 9 月和 10 月分界的窗口。相邻窗口重合 29 天，亏损窗口数不能解释为未来亏损概率。整段行情约只够三个互不重叠的完整 30 天。</p>
{tab('测试条件|期末最差起点|最差期末 U|最低点所属起点|期间最低 U|最大回撤|期末亏损|曾低于80 U',[first(c) for c in ['standard','double','badfill','single','single2','reduced','reduced2','budget','budget2']])}
<p>普通成本最差期末来自 9 月 20 日至 10 月 20 日零点前。29 笔中 11 笔净赚，18 笔初始止损共亏 32.20 U，10 笔移动保护赚 1.65 U，另 1 笔到期赚 1.60 U，主动止盈 0 笔。9 月 15 日起跑的账户在 10 月 14 日 21:47 这一分钟录得 69.55 U。两项最低值发生在不同窗口。</p>
<div class="wrap"><div class="leg"><b style="color:#006b67">━ 原仓位</b>　<b style="color:#b44521">━ 原仓位双倍成本</b>　<b style="color:#5269bc">━ 15 倍两仓双倍成本</b></div>{chart()}</div>
<small>横轴为各独立账户的起跑日，纵轴为第 30 天结束时剩余的 U。横向比较起跑日期，不能连乘收益。手机上可左右滑动表格与图。</small>
<p>原仓位的普通及双倍成本窗口均无保证金不足拒单。双倍成本再叠加止损分钟不利成交时，84 个窗口期末全部亏损。该项将所有分钟内触发的止损按估算触线价和同分钟最不利成交极值中更差者再加滑点处理，是刻意偏严的情景，分钟内的事件先后不可见。</p>
<h2>02　不中途重置本金的结果</h2>
{tab(heading,[cont('FXG','standard',x) for x in ['Sep','Oct','Nov','main','last']]+[cont('FXG',c) for c in ['standard','double','badfill','reduced','reduced2','budget','budget2']])}
<small>前五行分段各自从 100 U 起，不能相加。最近 30 天从 11 月 23 日 10:00 开始。其余行每种配置只在 9 月 1 日注入一次 100 U，保留跨月持仓、已实现损益和未实现盈亏，直到样本结束。最低权益与从途中峰值开始计算的最大回撤不同。</small>
<h3>三项要求只满足了主动止盈规则</h3>
<ul><li>合并净胜率以扣除手续费、滑点与资金费后净盈亏严格大于零的已平仓笔数作分子。全程 90 / 179，距离 75% 尚差 24.72 个百分点。多头 40 / 78，净赚 1.58 U。空头 50 / 101，净亏 1.52 U。</li>
<li>同一账户完整自然月开仓分别为 34、31、61 笔，前两月少于 40 笔。12 月截至 23 日 10:00 开 53 笔，未按完整月份计。</li>
<li>主动止盈须同时达到 2 倍初始风险距离和实际模拟净赚至少 4 U，30 次中最低 {base['least']:.4f} U。其余盈利来自移动保护 49 笔和到期盈利 11 笔。这些退出可以低于 4 U。实盘滑点与部分成交可能让获利低于下单时估算。</li></ul>
<h3>为什么近期盈利不能代表全程</h3>
<p>若从 10 月开始，净赚 21.14 U。加回此前留出的 9 月，最终只净赚 0.0574 U，平均每笔约 0.00032 U。全程初始止损 86 笔共亏 159.31 U。主动止盈共赚 138.82 U，移动保护赚 8.01 U，超时退出净赚 12.54 U。普通成本下约 20.22% 的分钟有持仓。历史资产最低点出现在 11 月 5 日 03:59 这一分钟。</p>
{tab('连续全程|滑点前价格收益 U|手续费 U|模拟滑点 U|净资金收付 U|净盈亏 U',[[names[c],f(a['pnl']+a['feeTotal']+sum(v['slip'] for v in a['trades'])-a['funding']),f(a['feeTotal']),f(sum(v['slip'] for v in a['trades'])),f"{a['funding']:.4f}",f"{a['pnl']:.4f}"] for c in ('standard','double','reduced','budget') for a in [rec(cfg=c)]])}
<p>手续费和滑点均为假设。费用前价格收益由本次执行路径反算，滑点已经进入开平仓成交价，表中只拆解一次。成本翻倍会改变净止盈与保护价，导致后续成交路径也变化。用标记价直接代替成交价的对照净赚 4.10 U，用成交 K 线估价后只剩 0.06 U。</p>
<h2>03　五笔同向交易如何耗尽本金</h2>
<p>每笔 5 U 是初始保证金预算。原规则最多 5 个不同币种，开仓名义合计接近 750 U，起始有效杠杆接近 7.5 倍。权益下滑后如果照开固定金额的仓位，有效杠杆会上升。五笔同向同时逆行 1%，未先止损的毛损失约 7.50 U。每笔分配的保证金不会限制全仓损失。</p>
<div class="warning"><b>历史持仓快照和假设冲击要分开看。</b> 连续回放在 11 月 14 日 23:48 录得权益 67.12 U，五个币种全部做空，名义合计 739.88 U，有效杠杆约 11.02 倍。如果止损都来不及成交，同时逆向跳价 10%，毛损失约 73.99 U，已经超过当时的全部权益。这个快照位于连续回放的第 3 个月。10% 跳价是假设，无法推断发生概率或强平价格。</div>
<p>每分钟开盘完成仓位调整后，分别假设五币全部上涨或全部下跌 10%，取较差的净方向冲击，再减估算退出成本。84 个首月中最差的这一项原仓位普通成本为 22.42 U，双倍成本为 7.77 U。只检查这一种同步冲击，未覆盖个别币种跳水、连续异动、平台故障和成交中断。</p>
<p>按 12 月 23 日读取的 OKX 公开第一档维持保证金率，BTC、ETH、SOL、XRP 为 0.4%，BNB 为 0.65%，已核对张数均在该档。估算余量为权益减每仓绝对名义额乘以该币档位费率与模拟平仓手续费率之和。首月普通成本记录中的最低余量约 68.87 U。它只用于检查量级，未复刻历史档位变动、风险引擎、撤单、分段强平和穿仓处理。<a href="https://www.okx.com/help/iii-single-currency-margin-cross-margin-trading">OKX 全仓保证金说明</a>明确说明触发条件与账户维持保证金率有关。<a href="https://www.okx.com/en-eu/help/how-to-set-up-profit-and-stop-loss-of-contract-transactions">OKX 止盈止损说明</a>也提示，触发后可能没有成交。</p>
<h2>04　六组规则与两项风险对照</h2>
{tab('入场方案|全期笔数|净胜率|9/10/11月开仓|净额 U|最大回撤|双倍净额 U|双倍最差首月余额 U',[trial(i) for i in ids])}
<p>表中均保留 30 倍、最多 5 仓。六套方案没有一套同时满足三项门槛。前方空间过滤的全期胜率最高，但只有 52.55%。它舍弃了不少交易，9、10 月仅 27 和 23 笔，双倍成本仍亏 39.54 U。根据同一批行情选择它会带来选择偏差。</p>
<p><b>排除扫高低反转与现有退出规则的组合。</b> 该规则允许逆小时方向开仓，原退出逻辑在下个 15 分钟检查仍发现方向相反便退出。普通成本全程 272 笔中 225 笔这样退出，净亏 96.71 U。11 月 12 日起的双倍成本首月仅剩 4.81 U，后续有 16 次开仓检查因保证金不足被挡住，检查次数不等于交易数。它是另一候选版本，不能拿来描述原波段的亏损。</p>
<h3>哪项改动对减少损失更有用</h3>
<p>固定 30 倍且只开一仓时，首月普通成本最低 77.73 U，连续全期仍亏 6.49 U。每个方向各限一仓的补充测试中，这段历史恰好未出现反方向并存，结果与单仓相同。固定每单 5 U、改为 15 倍并限制两仓，单笔名义最多 75 U。首月普通成本最低 86.92 U，双倍成本最低 83.46 U。连续全期双倍成本仍亏 23.75 U。减少风险来自压低名义仓位和限制并发，单纯调整杠杆设置同时保持名义额不变不会减少价格损失。</p>
<p>看过主结果后又做了一个按权益缩仓的探索性对照。用 E 表示账户权益，L = 初始止损距离比例 + 2 ×（单边手续费率 + 单边滑点率），A 为已有各仓初始名义额乘对应 L 的总和，G 为当前总名义。新单名义上限 = max(0, min(150, 0.01E/L, (0.02E−A)/L, 2E−G))。保留 30 倍设置和 4 U 的主动止盈下限。5 U 改作上限，普通成本实际每笔平均初始保证金约 2.25 U。其首月最差期末升至 86.59 U，但 84 个双倍成本窗口仍有 75 个亏损。1% 和 2% 为演示用的风险预算，不能承诺真实损失受限。这些调整均没有上线。</p>
<h2>05　复算口径与证据边界</h2>
<ul><li><b>数据与留出。</b> 9 月为事先留出的较早历史，10 月起行情参与过策略研究。9 月单独回放净亏 21.08 U，对原逻辑不利。它不是未来跟踪样本。此后再试的仓位对照均属探索。五币共 816,600 根研究期 1 分钟成交线及对应的标记价线，另有预热。1 分钟成交量汇总与缓存的 5 分钟量一致。研究期只有 BNB 出现 304 根零成交分钟，保存的逐笔开平仓未命中这些分钟。五币为固定币池，不能代表整个市场。</li>
<li><b>信号与成本。</b> 以已收完的 15 分钟和 1 小时标记价线构建信号，1 分钟后开始尝试入场，至信号后 5 分钟之前。偏离超过 0.5% 跳过当次检查。每根信号每方向最多一单，同币互斥。以成交线开盘近似成交基准，标记价负责触发与估值。单边手续费 0.05%，单边不利滑点 0.06%，翻倍情景分别为 0.10% 和 0.12%。这些是研究假设，未查用户的真实费率。按当日公开张数步长向下取整，价格触发线按 tick 取整。成交价为含滑点的模拟均价。</li>
<li><b>基线。</b> 参考最近 24 个已收小时的最高最低区间，收盘偏离中点超过全幅的 15% 定方向，小时 EMA20 方向与价格一致。15 分钟以此前 20 根通道突破后再确认或均线首次回踩确认入场。24 小时振幅至少 3%，ATR14/价格在 0.33% 到 1.5% 之间，单根振幅不超过 3 ATR。成交量与前 20 根中位数之比做多至少 1.5，做空至少 3。方向符号乘最近至少一小时前已结算费率须小于 0.01%。</li>
<li><b>其他入场。</b> PULL 用 1 小时和 4 小时 EMA20 同向，回踩 15 分钟 EMA20 后突破前柱。SWEEP 用前一北京日或已收 24 小时极值被突破后收回作代理。二者量比门槛为 1.5。MIX 按小时 ADX14 达到 25 时做回踩，否则做反转。LEVEL 过滤前日或前一完整 4 小时方向极值位于前方且距离小于 max(2.9%, 2倍止损距离+0.06%) 的信号。RANK 以 4 小时同向、相对 BTC 的 24 小时收益和量比排序。具体条件见随包代码。这些价格代理不能证明真实订单流吸收。</li>
<li><b>退出。</b> 初始止损距离为 min(2%, max(0.8%, 2 × ATR14/收盘价))。到 1 倍风险距离后，原规则多头按分钟开盘、空头按已收 15 分钟确认，将保护线推至至少 0.25% 或估计保本再加 0.11% 两者较远处。先检查止损，再检查双条件主动止盈，随后看小时方向反转及 12 小时时限。分钟内标记价触线按止损价乘同分钟成交开盘与标记开盘之比估算，再加不利滑点。开盘越过止损用当时成交开盘估算。主动止盈只按分钟开盘检查。不同规则间存在方向确认时序差异。</li>
<li><b>资金费与权益。</b> 用历史实际结算费率和结算前一分钟收盘标记价近似结算金额。按带方向的币数 × 价格 × 费率取负号计入。费率不翻倍，窗口右端先结算退出，不再收取下一期资金费。测量分钟开盘、成交事件及分钟收盘权益，回撤按此前峰值计算。未见分钟内所有报价或订单簿。入场前检查可用保证金，不设置亏损停开，不将账面低于 5 U 直接算作强平。</li>
<li><b>复核。</b> 42 组策略及配置共 3,528 次滚动回放，另有 294 组含逐笔明细的回放。独立按合约乘数、开平价格、费率、方向复算 24,537 条重复场景下的交易记录，并核对逐笔资金费、权益、主动止盈和同币互斥。它们并非独立成交样本。主结果的样本仍是 179 笔。</li></ul>
<p class="note">公开数据可查阅 <a href="https://www.okx.com/historical-data">OKX 历史归档</a>、<a href="https://www.okx.com/docs-v5/en/#public-data-rest-api-get-instruments">合约规格</a>及<a href="https://www.okx.com/docs-v5/en/#public-data-rest-api-get-position-tiers">全仓仓位档位</a>。8 至 9 月资金费归档与已有公开数据重叠 226 条，全部一致。所有结论只针对本次 OKX 数据，不能外推到币安或用户账户。</p>
<h2>06　是否放入 100 U</h2>
<p><b>目前不放入真实资金，保持原有模拟和网格不变。</b> 减少开仓规模有助于控制已观察到的损失，仍没有解决策略对成本高度敏感的问题。若继续研究，先冻结下一版规则，在新的未看行情记录信号时的买一卖一、成交深度、止损触发与可成交价，核算扣费后收益。三项交易标准与成本压力都应复核。仅靠高胜率不能保证本金安全。</p>
</main></body></html>"""
Path('100U首月风险复核.html').write_text(page,encoding='utf8')
print('report OK')
