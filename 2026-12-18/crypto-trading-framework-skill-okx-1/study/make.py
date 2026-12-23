from stats import *
from html import escape
latest=get('latest');D=latest['state']
assert all(D['accounts'][k]['ledger']==a['ledger'] for k,a in d['accounts'].items())
assert all(x['fit'] and x['fitout'] and x['signal']==x['dir'] and abs(x['fund']-x['fundRecon'])<1e-8 for x in au)
out=Path('../report');pages=[]
def start(label,h,sub):
 pages.append([label,h,sub,[]])
def add(s):pages[-1][-1].append(s)
def p(s):add('<p>'+s+'</p>')
def h(s):add('<h2>'+s+'</h2>')
def box(s):add('<aside>'+s+'</aside>')
def note(s):add('<small>'+s+'</small>')
def tab(cols,rows,tiny=False):
 add('<div class="wrap"><table class="'+('tiny' if tiny else '')+'"><thead><tr>'+''.join('<th>'+i+'</th>' for i in cols.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(i)+'</td>' for i in row)+'</tr>' for row in rows)+'</tbody></table></div>')
def n(x,z=2):return '—' if x is None else f'{x:.{z}f}'
def pn(x,z=2):return '—' if x==None else f'<b class="{"pos" if x>0 else "neg" if x<0 else ""}">{x:+.{z}f}</b>'
def avg(a):return st.mean(a) if a else None
def price(x):return f'{x:.6f}'.rstrip('0').rstrip('.')
def link(u,t):return f'<a href="{u}">{t}</a>'
def bar(label,x,scale):
 return f'<div class="bar"><span>{label}</span><div><i style="width:{abs(x)*46/scale}%;{"left:50%;background:#087761" if x>0 else "right:50%;background:#ba5235"}"></i></div>{pn(x)}</div>'
start('01　结论','OKX 永续合约模拟盘复盘','第二轮　/　2026.12.14 至 12.18　/　北京时间　/　金额均为 USDT')
box('最值得检验的是交易成本能否被覆盖。15 分钟组在云端净赚 2.36 U，但去掉最大盈利一笔就变成 −1.47 U。历史样本外的两个窗口合计亏 1.34 U。没有一项改动同时通过分段稳定性和双倍成本检验。')
h('先看云端已发生的交易')
tab('策略|平仓|盈利|权益|净盈亏|收益率|最大回撤|现仓',[[name,k['n'],k['wins'],n(k['eq'],4),pn(k['net'],4),pn(2*k['net'])+'%',n(k['dd']*100)+'%','空仓'] for name,k in [('短线账户',bk['breakout']),('波段账户',bk['base'])]])
p('两个账户各以 50 U 独立起算。短线 5 笔全是旧假突破。12 月 17 日 02:06:37 改为顺势突破后，尚未开单，改版后权益变化 0 U，胜率无定义。不能用旧亏损给新版打分。')
h('样本外净额对比　·　两个独立 15 天窗口')
for k in keys:
 for v in ['ref','wait']:add(bar(title[k]+' · '+variants[v],metric(k,v)['p'],83))
note('每段重新投入模拟本金 50 U。两段盈亏按金额相加以比较同一策略，不是一个账户连续交易的余额，也不代表两个账户合并。')
h('最可能推翻结论的证据')
p('波段仅避开上次结算的付费方向，两个窗口分别赚 6.17、5.54 U，最大回撤降至 36.37%。但双倍成本亏 29.84 U。过滤可能改变了方向暴露，实际节省的资金费解释不了这段差异。')
p('旧假突破多等一根确认，样本外由 −82.51 U 改善到 +0.20 U，但只剩 83 笔，且双倍成本亏 30.12 U。现行短线加确认后每笔反而更差。')
note('仅研究。云端只读，未部署、未调参、未操作持仓或真实资金。第 1 轮和其他交易所的回放不计入本报告。')
start('02　审计','账户、代码与数据边界','快照抽取与行情重建分开进行。下述时间均为 2026 年北京时间。')
p(f"核查 tide50-paper-20261214-v3，OKX 公开行情、USDT 线性永续、模拟全仓。12-14 04:29:49 启动，计划 12-29 04:29:49 到期。逐笔冻结在 {stamp(d['last'])}，最近完整信号 {stamp(d['signalClose'])}。复核至 {stamp(D['last'])}，共 {D['cloudCount']} 次有效采样，下一次唤醒 {stamp(latest['next'])}，账本无变化。")
p('累计 69 次采样或信号异常，含限流；4 段超过 150 秒，扣除正常间隔后估计缺测 8.01 分钟。两账户无在仓、无异常停单。信号收盘和轮询有时差，未补造缺口交易。')
tab('缺口开始|恢复|相隔秒数',[[stamp(t),stamp(u),n((u-t)/1000,1)] for t,u in d['gaps']])
h('四个阶段不能直接比较收益率')
tab('生效时间|执行条件|短线笔数 / 净额|波段笔数 / 净额',[
['12-14 04:29:49','按风险预算取整，带停单','3 / +0.0015','4 / −0.0407'],
['12-15 14:12:35','每笔 150 U，仍有账户退出','1 / −0.7341','1 / −0.7410'],
['12-16 17:40:37','取消停单，允许五币并持','1 / −1.2866','11 / +3.1383¹'],
['12-17 02:06:37','仅短线换为顺势','0 / 0','波段规则未变']])
note('¹ 波段 11 笔涵盖 12-16 17:40:37 至快照全部成交，包括跨过短线改版的持仓。')
p('最初按 min(10, 20%权益, 0.2%权益÷(止损比例+0.22%)) 计算短线名义上限，波段对应 7.5、15%、0.4%，再按数量步长下取整。前两阶段每组一仓、每天至多两次，日亏 1%、本金亏 3%、连亏两次及同币冷却都可能阻止开仓。')
h('核验范围')
p('读取本地 engine、rules、okx、worker 四份源码和两份旧引擎，核对云端策略标记、切换时间、42 条开平仓、21 笔配对、余额、资金费。没有下载线上构建物逐字节比对。云端期末按最近有效标记价平仓。')
note('下文 S 为短线、B 为波段，按各自开仓顺序编号。全部表格的净收益均含模拟手续费、滑点和估算资金费。')
start('03　基线','当时究竟按什么规则下单','先固定边界和可用时间，再观察越界。所有收盘信号都只使用已结束的 K 线。')
h('三套规则共用的信号')
p('取最近 100 根 5 分钟标记价和 100 根小时线。15 分钟线从最近 96 根已完成且对齐的 5 分钟线聚合。A = 最近 14 根真实波幅的算术平均，每根为 max(高,前收) − min(低,前收)。令 C 为收盘，d 为多 +1、空 −1。')
p('小时位置 L = (小时收盘 − 24 小时区间中点) ÷ 区间宽度。L > 0.15 为向上，L < −0.15 为向下。5 分钟要求 A/C 在 0.22% 至 0.90%，15 分钟为 0.33% 至 1.50%。末根振幅不得超过 3A。')
h('旧短线　/　刺穿收回')
p('以前 20 根高低点冻结边界。下刺后阳线收回且高于下界 0.15A 以上做多，向上刺穿反之。要求 dL ≥ −0.35，到中点的顺向空间 ≥ 0.66%C。故即使小时方向向下，只要 L 未低于 −0.35 仍能抄底。')
h('现短线　/　顺势突破')
p('小时方向、收盘相对 EMA20 位置、EMA20 三小时变化同向。前 20 根区间宽 ≤ 6A，收盘越界 (0,1A]，同向实体 ≥ max(1.2A, 0.5%C, 70%振幅)，且优于前收。')
h('波段　/　二次确认')
p('排除末两根，以再前 20 根为通道。倒数第二根收在趋势端外，末根继续同向推进 (0,1.5A]。只限制确认这一步，未限制离原边界总距离，亦不强制触边回测。')
h('每分钟执行')
p('短线与波段信号分别在 3、5 分钟后过期，标记价与信号收盘偏差大于 0.3%、0.5% 时跳过。止损比例 R 分别为 1.8A/C 限在 0.6% 至 1.2%、2A/C 限在 0.8% 至 2%。入场价 P，止损 P(1−dR)，止盈 P(1+2dR)，按最小价位向入场价取整。')
p('后续收盘有利变动 ≥ R 时止损一次移至 P(1+0.0025d)，按有利方向取整。优先检查止损，再查止盈、小时方向反转（旧假突破除外）、超时 2 或 12 小时。移动止损不保证净盈利。')
start('04　框架','把公开交易思路变成可证伪的规则','作者论点、研究代理与本项目实测分列。文末列一手资料，所有数值门槛均来自项目或本次实验。')
h('Adam　/　越界后能否留在区间外')
p('TradingRiot 从拍卖是否被接受、成交与价格推进、回测能否守住切入。主动成交增加但价格不再推进可以提示吸收，也可能继续背离。[1–2]')
p('这里用 20 根高低点代替区间，不称为成交量价值区。确认柱量比 V = 本柱成交张数 ÷ 前 20 柱成交张数中位数。D = (主动买张数 − 主动卖张数) ÷ 两者之和。成交用交易价蜡烛的张数，突破用标记价，避免混用。')
box('B11 多单的 D 为 −43.6%，价格仍收在上界之上，最终赚 2.44 U。与被动买入吸收卖盘相容，也可能是标记价和成交价不同步。缺逐档挂撤单和逐笔队列，无法确认吸收。')
h('CryptoCred　/　事先定义失效和风险')
p('前日高低要结合更大级别支阻，仓位要由可承受的损失反推。[3–4] 本文以前一完整 UTC 日（北京 08:00 切日）极值作为代理，未重建主观日线支阻。结构失效实验仅在后续收盘 d(C−边界) ≤ 0 时退出，仍保留硬止损。')
p('现行每笔 5×30=150 U。已含开仓滑点的成交价到止损若为 R，近似净损失为 150×(R+0.10%+0.06%) 再加净付资金费。若从下单前标记价算冲击，两端滑点都要计。二者不能重复。')
h('Arthur Hayes　/　方向和持有成本分账')
p('交割合约基差 F/S−1 依赖到期日；永续没有固定收敛日。[5–6] 本研究仅有永续成交收盘相对同标的指数的溢价与历史结算率。交割、现货可成交价及双腿融资缺失，无法验证套保收益。')
p('跨结算现金流 = −有向数量 × 结算参考标记价 × 已实现费率。以开仓时间 < 结算点 ≤ 平仓时间入账，按代码取结算前一小时线收盘。费率过滤只看已公布的上次结算，不预测下一次。')

start('05　归因','每笔交易的成本从哪里来','下表按开仓顺序。毛额从账本反推未加滑点的标记价，正资金费为收入，负数为支出。')
au.sort(key=lambda r:(r['k']=='base',r['id']))
def sym(o):return o['sym']+('多' if o['dir']==1 else '空')
tab('编号|方向|开仓|分钟|名义 U|毛额|手续费|滑点|资金费|净额 U',[[o['id'],sym(o),stamp(o['t'])[3:11],round(o['mins']),n(o['amount']),pn(o['gross'],4),n(o['fees'],4),n(o['slip'],4),n(o['fund'],5),pn(o['net'],4)] for o in au],True)
note('开仓时间为 12 月日、时、分。原始时间、价格、数量、费率及重算指标见附件。')
for name,k in [('短线',bk['breakout']),('波段',bk['base'])]:
 p(f"<b>{name}</b>　{n(k['gross'],4)} − {n(k['fees'],4)} − {n(k['slip'],4)} + {n(k['fund'],5)} = {pn(k['net'],4)} U（各项四舍五入）。")
p('波段摩擦 4.0033 U，占标记价净毛利 63.1%，占所有正毛利之和 23.5%。短线毛额已为负，摩擦再损失 0.7168 U，占净亏损约 35.5%。S02 是唯一毛赢净亏。')
note('有向数量 q，方向 d，开平模拟成交价 P₀、P₁。标记价 m₀=P₀/(1+d×0.0006)，m₁=P₁/(1−d×0.0006)。毛额 q(m₁−m₀)，滑点 = 毛额 − q(P₁−P₀)。')
start('06　入场质量','有信号，不等于值得承担同样风险','质量分层只使用入场时可观察的特征。分层规则是在看到云端盈亏后设计，属于事后诊断，不能当独立预测。')
p('距离 X=d(C−边界)/A。旧假突破取收回的那条边，趋势突破取被越过的边。X>1、已有两笔同向仓位、或逆小时方向，任一满足即列低优先。其余量比 ≥1.5 且有收回或回测证据列强候选，余者一般。波段回测要求确认柱触及边界后收在趋势侧。')
tab('编号|评级|X|量比|主动差%|增仓%|溢价bp|同向已有|偏移bp|平仓原因',[[r['id'],r['quality'],n(r['dist']),n(r['vr']),n(100*r['delta'],1),n(r['oi']),n(r['premium'],1),r['held'],n(r['shift'],1),r['why']] for r in au],True)
note('主动差 = D×100。增仓为该信号周期持仓张数变化率。溢价为永续成交收盘相对指数，1 bp=0.01%。偏移为 d×(开仓标记价/C−1)×10000。同秒先后按账本排序，不代表真实市场先后。')
p('强候选 3 笔中 2 胜，S04 仍亏；一般 7 笔中 4 胜；低优先 11 笔中 2 胜，B06、B13 都是大赢家。21 笔均重现原方向，没有确认的违规开仓。B15、B16 下一根收盘失守，是事后失效最明确的两笔。')
start('07　单笔复盘','短线与早期波段的盈亏路径','有利与不利幅度按完整持仓分钟高低价相对开仓标记价计算。排除开平当分钟，因此可能低估极值。')
reason={
'S01':'顺小时做空，60 分钟后续走势转弱。持有期有利幅度接近止盈，最终在两小时超时退出。仅小额仓位，不能外推到 150 U。',
'S02':'逆小时做多，收回已达 1.04A，约 64 分钟后收盘再失守。超时退出时毛赚 0.0158 U，摩擦约 0.0191 U，成本吃掉全部价格收益。',
'S03':'小时位置 −0.30 仍获准做多，约 14 分钟后收盘跌回下界。最大有利幅度不足 0.6% 的初始止损距离，随后触发止损。出场后又逆行 1.37%。',
'S04':'小时中性、量比高，入场后仅有约 0.08% 有利波动。5 分钟后旧日风险阈值先触发，尚未到逐笔止损；后续一小时收复入场价，未达原目标。该停单规则已取消。',
'S05':'小时位置 −0.34，贴近逆势禁入线。收回已达 1.04A，开仓又偏贵 15.7 bp。反弹不足，33 分钟后止损。随后一小时继续下跌，缺乏放宽止损的依据。',
'B01':'下破后确认柱没有回踩，主动买量占优。空单几乎没有顺向空间，约 29 分钟后收盘反越边界，最终止损。此后反弹未让空单回到入场价。',
'B02':'做空后发生有利波动，移动止损触发。毛利约 0.012 U，扣除约 0.010 U 摩擦只剩微利。后续一小时虽继续有利，未触及原目标。',
'B03':'下破后持续走低，未回测边界仍能止盈。出场后一小时顺向净变化为负，说明强制等待回测会漏掉这类延续。',
'B04':'追空最明显。收盘已离边界 3.16A，成交前再顺向偏移 20.2 bp。量比 6.58 伴随减仓，低位延续不足，反弹触发止损。无法确定是否为集中平仓。',
'B05':'量比只有 0.77，空单先略有盈利，随后因旧日风险退出。开仓与平仓成本共约 0.331 U。后一小时对空单仍不利，不能把亏损完全归咎于过早退出。',
'B06':'第一批空单。离边界 1.17A 且主动差逆向，但顺势下跌足够止盈，单笔贡献 3.83 U。证明距离过滤会丢失盈利。',
'B07':'确认柱回测守住，量比 2.96，主动卖出占优。最大有利幅度超过目标，止盈后一小时反向 1.16%，退出保留了收益。',
'B08':'第三笔同向空单。曾有利 1.00%，低于 1.46% 触发距离，未移止损。约 194 分钟后收回边界并转为止损，后续一小时继续逆行。',
'B09':'第四笔空单，主动差偏买。曾有利 0.86%，未到 1.14% 的移动条件，与 BTC 同一轮收回边界，随后止损。再持有一小时也未恢复。',
'B10':'第五笔空单。确认柱虽然回测，但主动买量占优且持仓张数回落。曾有利 0.78%，不足移动止损，反弹直接穿过止损，先于同批另两笔出场。',
'B11':'回测后距原边界仅 0.12A，即便主动卖量明显偏高，价格仍推进至目标。单纯要求主动差同向会错过这一笔。',
'B12':'量比 1.55，确认柱守住，主动差与增仓均同向。止盈后仍有延续，单笔存在继续持有的空间，需结合整组目标实验判断。',
'B13':'同币上次止盈后约 26 分钟再入场。虽离边界 1.10A、主动差为负，仍出现强延续并止盈。与 B14 同时做多却走出相反结果。',
'B14':'确认柱没有触边，量比 1.35。曾有利 0.80%，未到 0.88% 的移动阈值。收盘失守后止损，但此后一小时触及原目标，是止损偏早的最强个例。',
'B15':'第三笔同向多单。虽回测，主动差却偏卖；下一根 15 分钟收盘已失守。止损后一小时重回入场价，未到原目标，较像结构破坏后反弹。',
'B16':'距边界 1.34A，价格上升伴随持仓张数减少。下一根收盘即失守，最高有利幅度仅 0.17%，最终止损，另付资金费约 0.0149 U。后续不足一小时，不填补。'}
def cases(rows):
 for r in rows:
  add(f"""<article><b>{r['id']}　{sym(r)}　{stamp(r['t'])[3:11]} → {stamp(r['xt'])[3:11]}　{pn(r['net'],4)} U</b>　<em>有利 {r['path']['fav']:+.2f}%　不利 {r['path']['adv']:+.2f}%</em><br>{reason[r['id']]}</article>""")
cases(au[:7])
start('08　单笔复盘','波段的五币空单','B06 至 B10 为同方向重叠持仓。分币种核算，不视为五次独立验证。')
cases(au[7:15])
start('09　单笔复盘','多单、追价与出场时点','12 月 17 日中午到次日凌晨。B16 只有约 10 分钟的后续完整分钟线。')
cases(au[15:])
h('追涨杀跌如何定义')
p('将 X>1 定义为距边界偏远，不能直接认定交易无效。波段 4/16 笔合计 +5.45 U，其中 B06 和 B13 的贡献大于 B04、B16 的亏损。旧短线 2/5 笔偏远，都是做多，合计 −1.29 U。实际下单标记价相对信号收盘的绝对偏移最高 21.1 bp，未越过对应偏离限制。')
p('历史样本外波段有 90/185 笔距边界超过 1A，合计 −12.90 U。改为硬过滤后，新路径净额反而从 −1.34 降至 −3.50 U。过滤改变仓位占用和后续可入场机会，不能把删除亏损单等同于回测。')
note('以上原因只描述实际价格、规则与记账机制。涨跌背后的交易者动机和消息冲击无法从这些数据确认。')

start('10　风险','看似五个币，实际暴露有多集中','同一窗口内多个合约同向运动，会叠加账户损失。以下只统计波段账户，不跨账户净额相抵。')
h('一次集中的证据')
p('12 月 17 日 00:00 至 00:36 五币空仓重叠约 36 分钟，初始名义额合计 750 U，约为期初本金的 15 倍。ETH 和 SOL 共赚 6.8964 U，XRP、BNB、BTC 在约 14 分钟内接连止损，合计 −6.5146 U。五笔最后只赚 0.3818 U。')
p('波段第 3 笔及以后同向入场有 B08、B09、B10、B15，合计 −8.4358 U。只看这四笔会高估限仓好处。同秒开仓按 BTC、ETH、BNB、SOL、XRP 的程序顺序分配，靠后币种有顺序偏差。')
h('样本外同向仓位实验')
tab('规则|三笔以上时间%|最多同向|净额 U|最深回撤%|双倍成本 U',[[title[k]+(' 原' if v=='ref' else ' 限二'),n(a['cluster']),a['peak'],pn(a['p']),n(a['dd']),pn(metric(k,v,2)['p'])] for k in keys for v in ['ref','cap'] for a in [metric(k,v)]])
p('波段限二能减少极端同时暴露，但两段收益变动方向相反，整体少赚 6.94 U。将其视为降低尾部暴露的研究选项，不能声称增厚收益。')
h('压力与可交易性')
p('若五仓同向逆行 1%，按开仓名义额近似，毛损 7.50 U，另有约 1.65 U 往返成本。假设尚未先止损或强平。按每笔 5 U 初始保证金，五笔占用 25 U；全仓下亏损可超过这笔保证金。')
tab('合约|每张币数|最少币数|币数步长|价格档|最大市价币数',[[s[:-4],price(q['unit']),price(q['minqty']),price(q['step']),price(q['tick']),n(q['maxqty'],1)] for s,q in data['rules'].items()])
note('按本次 OKX instruments 元数据。14 笔 150 U 模拟开仓都未对齐当前数量步长。实际需按步长向下取整并重查最小张数。模拟未建维持保证金档位、强平和冲击模型，无法给出精确强平价。[7–9]')
start('11　实验设计','60 天 OKX 历史回放','历史标记价与云端账本完全分开。每种方案、账户和窗口都从 50 U 开始。')
tab('时段（北京零点，右端不含）|用途|处理',[
['10-08 至 10-14','预热','只计算指标'],['10-14 至 10-29','开发核对','核对引擎，小时流量与 OI 不足'],['10-29 至 11-13','验证','检查方向及代价'],['11-13 至 11-28','样本外 A','独立 15 天'],['11-28 至 12-13','样本外 B','独立 15 天']])
p('同一五币池，每币校验 95,040 根 1 分钟标记价和 19,008 根 5 分钟成交量线，另取历史资金费。按开盘时间聚合 5 分钟及小时线，复用 derive、cycle、settle、finish。研究引擎与未改动引擎对同组基线逐笔及最大回撤断言一致。')
p('每分钟以该分钟开盘标记价决策，信号只含先前已收盘线。期末按最后一分钟收盘价结算。只用离散观测点触发，分钟内最高最低不参与成交，不假设同根先止盈。线上通常在分钟内第 30 多秒检查，回测不会完全复现轮询、报价延迟或缺口。')
p('先冻结方案，逐项只改一个条件。三个基线均沿用当前每笔 150 U、五币并持与成本假设，另外单列原始小额和停单版本。固定币池与当前交易规格有幸存者及规格变动偏差。旧研究见过同区间币安行情，时间外对照不等同全新未知行情。')
h('主实验与通过门槛')
p('旧假突破等下一根同周期收盘超过触发柱顺向极值，且仍在原区间。两类趋势信号等下一根触及旧边界并顺向收在外侧。均要求确认时小时方向不反向。从确认后首次可成交标记价开仓，按确认时 ATR 重新定止损，未确认即放弃。')
box('两个样本外窗口都净赢、每窗至少 20 笔、双倍成本合计仍为正，才值得进入下一轮独立模拟。没有方案通过。')
note('总净额是各段净额相加。最大回撤取各窗口分钟盯市权益相对历史峰值跌幅之最大值，包含浮盈亏。暴露为至少持有一仓的分钟占比。双倍成本将单边手续费 5→10 bp、滑点 6→12 bp，资金费不变，完整重新成交。')
start('12　结果','延迟一根确认，实际付出了什么','样本外 A、B 合计 30 天。R 指初始止损距离。所有表格金额为 U，正负均已扣模拟成本。')
def mrow(k,v,c=1):
 a=metric(k,v,c)
 return [title[k]+(' 原' if v=='ref' else ' 等'),a['n'],n(a['wr'],1),pn(a['avg'],3),pn(a['p']),n(a['dd']),n(a['exp'],1),n(a['legs'],2)]
for c in [1,2]:
 h('常规成本' if c==1 else '双倍手续费和滑点')
 tab('策略|笔数|胜率%|均净|总净|回撤%|暴露%|平均仓数',[mrow(k,v,c) for k in keys for v in ['ref','wait']])
h('按币、方向、原始信号时间配对')
tab('策略|重合|漏掉原单|其中盈利|漏掉净额|新入场|重合净额差',[[title[k],m[0],m[1],m[2],pn(m[3]),m[4],pn(m[5])] for k in keys for m in [matched(k,'wait')]])
p('旧假突破等确认后，重合的 45 笔反而少赚 14.61 U，主要改善来自错开大批亏损。旧版在 B 段仅余约 4.33 U，已不足再开标准仓，因此不同版本可交易机会也不同。')
p('15 分钟组等待回测后，净额仅改善 0.83 U，平均每笔由 −0.007 降至 −0.017 U。直接过滤会漏掉 71 笔盈利。现行顺势组也没有单笔改善。')
note('信号配对不保证成交价、止损价、持仓时长一致。漏掉与新增还受同币占仓、资金余额和时效影响，不能解释为纯因果效应。')
start('13　事件分析','突破后守住、没回踩还是失败','以独立信号为单位，允许事件重叠。与有资金约束的组合回放分开。只纳入两种入场都可追踪 60 分钟的事件。')
rows=[]
for k in keys:
 a=[g for g in G if g['key']==k and g['seg']>=3]
 for cl in ['全部','确认','未触及','触及未确认','失守']:
  z=[g for g in a if cl=='全部' or g['cls']==cl]
  if z:rows.append([title[k],cl,len(z),n(100*len(z)/len(a),1),pn(avg([g['now'] for g in z]),3),pn(avg([g['later'] for g in z if g['later']!=None]),3),pn(avg([g['drift'] for g in z]),1)])
tab('策略|次根状态|事件数|覆盖%|直接均净|确认均净|位移 bp',rows)
p('直接组在原信号后按下一分钟开盘入场；确认组只做“确认”事件，从次根确认后开始。均固定持有一小时，扣双边常规成本及跨点资金费，不使用组合止盈止损。位移为次根相对原信号收盘的有向变化，正值代表追价。')
p('“失守”指下一收盘不在交易方向一侧。对旧假突破，确认指越过触发柱高低且仍在区间，未触及和触及未确认仅描述未通过者是否再碰原边界。对趋势组，未触及意味着继续在外侧但没有回测。空格表示该类不下单。')
box('现行顺势 30 个不回踩事件直接做平均赚 0.679 U，强制回测会错过。旧假突破确认事件平均晚 24.23 bp，直接均净 +0.123 U，等待后 −0.251 U。事先不知道次根类别，不能按事后标签回填成交。')
h('不同周期有分歧时')
p('5 分钟收回时，尚未收盘的 15 分钟不得参与判断。后者若最终收在外侧，按自己的规则更新，不抹掉先前信号。账户独立，事件结果不能相加。')
start('14　公式','十项改动如何复现','同一基线每次只改一项，未叠加挑选最佳组合。主检验是等待确认，其余为探索性诊断。')
tab('实验|精确定义与时点',[
['次根确认','见第 11 页。只等一根，不回填原价。'],
['放量','信号周期成交张数 ≥ 1.5 × 前 20 根成交张数中位数。'],
['避净付方','取早于信号收盘 15 分钟以上的最近结算率 r，要求 d×r ≤ 0。'],
['同向 ≤ 2','同账户同方向在仓数 ≥ 2 时拒绝该次新开仓，同秒按程序顺序。'],
['离边 ≤ 1 ATR','d×(信号收盘−冻结边界)/A ≤ 1。现短线已具备此条件。'],
['结构失效','止损止盈及方向检查后，后续同周期收盘 d×(C−边界) ≤ 0 即平。'],
['止损 ×1.25','只扩大初始止损，原 2R 目标与 1R 移动阈值不变，名义额不变。'],
['止盈 2.5R','仅将原 2R 目标调到 2.5R，移动规则不变。'],
['小时主动量同向','按信号时刻向下取整点 H，使用 [H−2h,H−1h) 的张数，要求 d×D>0。'],
['小时增仓','同一滞后小时的持仓张数相对再前一小时增长，即 OIₜ/OIₜ₋₁>1。']])
p('小时主动量与增仓是探索性补充，两项仅在验证、样本外计算。5 分钟历史接口无法覆盖全期，使用已结束且额外滞后一小时的同合约统计，不把小时结论外推到逐笔吸收。')
h('下一步可证伪的风险实验，尚未回测')
p('若希望把同向 1% 冲击连同双边摩擦约束在权益的 b 比例，可用 ΣN × (0.01+0.0022) ≤ b×E。举例 b=5%、E=50 U，名义上限约 204.92 U，仅容纳一笔标准仓。b 是研究情景，不是合适风险率的结论。')
p('若按单笔结构失效位 S 定仓，理论上限 N ≤ B ÷ (|P−S|/P + 0.0016 + f)，其中 B 为允许亏损金额，P 为模拟成交价，f 为预估净付费率合计。再按步长下取整。跳价、强平和延迟仍能使实际损失越界。没有更改 5 U 配置。')

start('15　全量结果','旧假突破与现行短线','样本外 A/B 各 15 天。净额和双倍成本列为两段独立盈亏之和，回撤取两段最差值。')
def detail(k):
 h(title[k])
 rows=[]
 for v in variants:
  a=metric(k,v);b=metric(k,v,2);r=sel(k,v)
  rows.append([variants[v],a['n'],n(a['wr'],1),pn(a['avg'],3),pn(r[0]['pnl']),pn(r[1]['pnl']),pn(a['p']),n(a['dd'],1),n(a['exp'],1),pn(b['p'])])
 tab('单项|笔|胜%|均净|A|B|净额|回撤%|在仓%|双倍',rows,True)
detail('old');detail('edge')
note('旧版次根确认的总净额略正，但扣去其中最好一笔即亏 3.32 U。现行短线所有单项样本外常规成本仍亏，延长目标改善净额却增加回撤。')
start('16　全量结果','15 分钟确认突破','相同公式、相同币池。金额以 U 计。按两个窗口分别看，防止单段强行情掩盖亏损。')
detail('base')
h('哪几个候选值得继续观察')
p('避净付方在验证期 +3.11 U，样本外两段均正。原规则中按上次费率会付款的 70 笔合计 −7.46 U，其余 115 笔 +6.12 U。改动后资金费收入总计仅 +0.0725 U，结果主要来自改变入场集合。SOL 和 XRP 在过滤后仍分别亏约 6.3、6.6 U。')
p('小时主动量同向的验证期为 −8.61 U，样本外变正，但 BTC、BNB 合计贡献约 31.3 U，超过组合净额。增仓过滤的高收益集中在 B 段；放量亦集中于 B 段。')
h('旧版执行方式会改变结论')
legacy=get('legacy')
rows=[]
for f in ['before-150','before-continuous']:
 for k in ['breakout','base']:
  for c in [1,2]:
   a=[r for r in legacy if r['v']==f+str(c) and r['k']==k and r['seg']>=3];z=sum(r['n'] for r in a);profit=sum(r['pnl'] for r in a)
   rows.append([('小额' if f=='before-150' else '150 U')+('短线' if k=='breakout' else '波段'),c,z,n(sum(r['w'] for r in a)*100/z,1),pn(profit/z,3),pn(profit),n(max(r['dd'] for r in a)),n(st.mean(r['exp'] for r in a),1)])
tab('带暂停原版|成本倍数|笔|胜率%|均净|总净|回撤%|暴露%',rows,True)
note('用两份旧引擎的原始仓位、停单和冷却逻辑，统一喂入旧假突破与波段信号及当前合约规格。结果不可与不限次版本等风险比较。')
start('17　环境','趋势、波动与跨币集中度','样本外常规成本基线。每格为笔数 / 净额 U。按同一组交易重复切分，各行不可相加。')
def by(a):return str(len(a))+' / '+pn(sum(x['net'] for x in a)) if a else '—'
rows=[]
for name,fn in [('多单',lambda r:r['side']==1),('空单',lambda r:r['side']==-1),('高波幅',lambda r:r['atr']>=(.75 if r['key']=='base' else .50)),('常规波幅',lambda r:r['atr']<(.75 if r['key']=='base' else .50)),('突破前日极值',lambda r:r['ext']),('未越前日极值',lambda r:not r['ext']),('小时方向一致',lambda r:r['regime']=='顺向'),('小时中部',lambda r:r['regime']=='中部'),('逆小时方向',lambda r:r['regime']=='逆向')]+[(s,lambda r,s=s:r['s']==s+'USDT') for s in ['BTC','ETH','BNB','SOL','XRP']]:
 rows.append([name]+[by([r for r in trades(k) if fn(r)]) for k in keys])
tab('环境或币种|旧假突破|现顺势|波段',rows)
note('高波幅按入场 ATR/收盘价，短线 ≥0.50%、波段 ≥0.75%，仅为描述分组。前日极值指多单高于昨日高点、空单低于昨日低点。不存在的分组留空。')
p('波段多单正、空单负；顺势短线正好相反。两套趋势规则在小时中部没有入场，不能据此断言横盘期表现良好。旧假突破三种小时环境均负。')
p('突破前日极值的波段净赚 19.95 U，未越界亏 21.29 U。现短线也有同方向差异。事后分组不等于提前过滤后的组合回测。需在未来独立窗口单独试验。')
h('相关性不只看同时开仓')
def corr():
 A=[];end=1797177600000-86400000
 for s in 'BTC ETH BNB SOL XRP'.split():
  x={r[0]:r[4] for r in get('bulk/'+s+'USDT-m')}
  A.append(np.diff(np.log([x[t-60000] for t in range(end-30*86400000,end+1,900000)])))
 return np.corrcoef(A)
C=corr();c=C[np.triu_indices(5,1)]
p(f"同一 30 天，五币 2,880 个同步 15 分钟标记价对数收益的 10 对 Pearson 相关系数，中位 {np.median(c):.2f}，范围 {min(c):.2f} 至 {max(c):.2f}。相关性会随行情变化，不能当作同时止损概率。")

start('18　反证','退出是否太早，信号是否可靠','延迟出场未必能拿到事后最高价。用相同的观测窗口和单项规则对照检验。')
h('账本的后续一小时')
p('10 笔普通止损中，9 笔有完整后续一小时，2 笔再触及模拟入场价，仅 B14 触及原目标。两笔日风险退出另列，S04 收复、B05 未收复。6 笔止盈中只有 B12、B13 的后续一小时末仍向原方向推进。')
p('从退出后下一完整分钟起算，以退出时未加滑点标记价为基准。触及入场价不代表扣费保本。B16 缺失后续，不加入分母。分钟高低仅诊断，不假设能按极值成交。')
tab('原规则|止损笔数|后触入场|止盈笔数|继续有利|止盈后均变动%',[[title[k],len(a),sum(t['again'] for t in a),len(b),sum(t['post']>0 for t in b),pn(avg([t['post'] for t in b]),3)] for k in keys for a in [[r for r in trades(k) if r['reason']=='止损' and r['post']!=None]] for b in [[r for r in trades(k) if r['reason']=='止盈' and r['post']!=None]]])
p('现行短线 19 笔止盈有 15 笔继续有利，值得研究延长目标；但 2.5R 仍亏 1.20 U。波段放宽止损后 A 段 +23.35、B 段 −10.88 U，双倍成本 −46.41 U。不能据单笔反弹统一放宽。')
h('配对日收益差的稳定性')
rows=[]
for k,v in [('old','wait'),('edge','wait'),('edge','target'),('base','wait'),('base','vol'),('base','rate'),('base','delta'),('base','oi')]:
 m,lo,hi=boot(k,v);a=matched(k,v);rows.append([title[k],variants[v],pn(m,3),n(lo,3)+' 至 '+n(hi,3),a[1],a[2],a[4]])
tab('策略|单项|日均差 U|95% 区间|漏单|漏赢|新增',rows,True)
note('30 个北京时间日，逐日含浮盈权益差减基线，整日配对有放回抽样 10,000 次，种子 1218。区间未校正多重比较、跨日依赖和资金不足，不能当未来保证。旧假突破的区间为正只表示比严重亏损基线好。')
start('19　成本与取舍','把交易方向和持仓成本分开','反事实回测的手续费、滑点按模型计算，未取得任何真实成交回报。')
tab('样本外|价格毛额|手续费|滑点|资金费|净额|每笔净额',[[title[k]+(' 原' if v=='ref' else ' 等'),pn(a['gross']),n(a['fees']),n(a['slip']),pn(a['fund'],4),pn(a['p']),pn(a['avg'],3)] for k in keys for v in ['ref','wait'] for a in [metric(k,v)]])
p('波段原规则每笔价格收益约 0.323 U，摩擦约 0.330 U。假设成交路径不变，允许的单边滑点约为 (59.7184−27.7539−0.0005)÷(33.3047/0.0006) ≈ 5.76 bp，低于模型的 6 bp。滑点变化也会改变平仓和后续信号，这只是局部平衡点。')
h('资金费与基差')
p('云端波段 8 笔跨结算，5 笔空单收取、3 笔多单支付，净 +0.01246 U，按每个合约的 realizedRate 与结算前小时收盘复算一致。短线没有跨点。旧假突破在上次费率对应的付款侧 106 笔亏 62.12 U，另一侧 73 笔亏 20.39 U。')
p('账本信号收盘时五币永续相对指数都为贴水，约 −7.7 至 −2.8 bp。B06、B13 贴水时分别做空、做多都盈利，贴水不能直接当反手指令。')
h('下一轮研究顺序')
p('<b>第一项</b>　波段优先离线验证避净付方。其验证期及两个样本外段都为正，但加倍成本敏感。同步记录当时可见费率、上次发布时间和净暴露，区分费率本身与多空偏向。')
p('<b>第二项</b>　旧假突破仅保留次根确认作为研究基准。现短线先观察止盈后的 60 分钟和 2.5R 对照。两者都不具备直接换入依据。')
p('<b>第三项</b>　同向上限作为风险实验单列，保留被拒绝的原始信号。若未来两段、每段至少 20 笔且双倍成本仍未通过，就不将其视为已验证收益改进。')
box('本轮只读研究。未把任何候选接入在跑的 Worker，没有建立新的交易账户，也没有改变定时检查。')
start('20　来源与复核','数据来源、误差和复核材料','资料访问日 2026-12-18。点击下方标题查看原文。人物资料只用于提出问题，实验门槛和业绩均不归于作者。')
sources=[
('TradingRiot · 2020-10-18','Auction Market Theory','https://education.tradingriot.com/auction-market-theory'),
('TradingRiot · 2020-11-12','Delta vs Liquidity','https://education.tradingriot.com/?p=4233'),
('CryptoCred · 2019-12-28','前日高低与日内方向','https://medium.com/@cryptocreddy/using-previous-days-high-low-for-intraday-bias-798fbd7d9509'),
('CryptoCred · 2018-07-07','仓位和杠杆','https://medium.com/@cryptocreddy/comprehensive-guide-to-position-size-and-leverage-2e27764ce9e0'),
('Arthur Hayes · 2017-02-28','Basic Basis Trading Strategies（检索摘录）','https://www.bitmex.com/blog/basic-basis-trading-strategies'),
('Arthur Hayes · 2023-03-08','Dust on Crust','https://cryptohayes.substack.com/p/dust-on-crust-300d4b5cf3ec'),
('OKX · 动态文档','V5 行情、合约与统计字段','https://www.okx.com/docs-v5/en/'),
('OKX · 2026-10-28 更新','永续资金费机制','https://www.okx.com/help/perps-funding-fee-mechanism'),
('OKX · 2026-08-11 更新','合约账户全仓规则','https://www.okx.com/zh-hans/help/iii-single-currency-margin-cross-margin-trading')]
tab('序号|资料与日期|原文链接',[[j+1,a,link(u,b)] for j,(a,b,u) in enumerate(sources)])
h('如何核查')
p('云端只读 snapshot 保存于研究目录。旧规则来自 before-150、before-continuous 归档，现行逻辑来自 rules.mjs、engine.mjs、okx.mjs、worker.mjs。所有 42 条价格反推后位于同分钟高低区间，21 笔方向复算一致，账户净额与权益相符。只能核对已开信号，不能仅凭账本认定没有漏单。')
p('OKX V5 的 market/history-mark-price-candles、history-candles、history-index-candles，public/instruments、funding-rate-history，rubik/stat/taker-volume-contract 与 contracts/open-interest-history。云端复盘行情截至 12-18 00:40，关联窗口的 1 分钟聚合与直接 5 分钟、小时线可比 OHLC 一致。')
p('五币各 1,438 个 5 分钟主动量观测与成交张数核对，最大相对偏差约 2.56%，不可当作精确逐笔数据。OI 为张数，无法区分主动新多还是被动新空。无排队、盘口深度、成交回执、保证金分档和真实账户费率。无法验证真实滑点、爆仓价、真实价值区或流动性提供者意图。')
note('随附压缩包含成交、回放、事件、分钟源数据摘要及脚本。独立窗口、样本选择、相关交易和非平稳行情均限制推广。')

css="""*{box-sizing:border-box}body{margin:0;background:#e6efef;color:#142f3b;font:15px/1.65 'Microsoft YaHei',sans-serif;font-variant-numeric:tabular-nums}section{background:white;width:794px;min-height:1120px;padding:42px 48px 54px;margin:16px auto;position:relative;break-after:page}section:last-child{break-after:auto}header,footer{display:flex;justify-content:space-between;color:#33716e;font-size:12px;letter-spacing:1px;font-weight:bold}header{border-bottom:3px solid #184755;padding-bottom:10px}footer{position:absolute;bottom:22px;left:48px;right:48px;border-top:1px solid #bfcece;padding-top:7px}h1{font-size:28px;line-height:1.3;margin:22px 0 9px}h2{font-size:17px;color:#075f60;margin:17px 0 5px}p{margin:9px 0}small,em{font-style:normal;color:#486272;font-size:12.5px;display:block}em{display:inline}aside{border-left:4px solid #bd8436;background:#fff5e2;margin:14px 0;padding:13px 16px;font-weight:600}table{border-collapse:collapse;width:100%;font-size:13px;margin:12px 0;line-height:1.45}th,td{text-align:right;padding:6px 5px;border-bottom:1px solid #dfe8e8}th{background:#174553;color:white;white-space:nowrap}td:first-child,th:first-child,td:nth-child(2):last-child,td a{text-align:left}td:first-child{white-space:nowrap;font-weight:600}tr:nth-child(even){background:#f1f6f7}.tiny{font-size:12px}.tiny td,.tiny th{padding:5px 3px}.pos,a{color:#08735a}.neg{color:#a63726}article{padding:10px 0;border-bottom:1px solid #cadadb;font-size:14px}.bar{display:grid;grid-template-columns:165px 1fr 66px;align-items:center;font-size:13px;line-height:27px}.bar div{height:17px;background:linear-gradient(90deg,#f4f7f8 49.85%,#738593 49.85% 50.15%,#f4f7f8 50.15%);position:relative}.bar i{height:13px;position:absolute;top:2px}.bar b{text-align:right}.wrap{overflow:auto}nav{max-width:794px;margin:auto;background:#103746;padding:16px;display:flex;flex-wrap:wrap;gap:12px}nav a{color:white;font-size:14px}section.compact{font-size:14px;line-height:1.5}section.compact article{font-size:13.5px;padding:7px 0}section.compact td{padding:4px}section.compact h2{margin-top:12px}section.compact p{margin:7px 0}
@page{size:A4;margin:0}@media print{body{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}nav{display:none}section{width:210mm;margin:0;height:296.6mm;min-height:0}.wrap{overflow:visible}footer a{text-decoration:none}}
@media screen and (max-width:800px){section{width:100%;padding:20px 15px;min-height:0}footer{position:static;margin-top:20px}h1{font-size:23px}table{min-width:540px}.bar{grid-template-columns:134px 1fr 52px;font-size:11px}header,footer{font-size:10px}}"""
doc='<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>潮汐研究室 · OKX 模拟盘复盘</title><style>'+css+'</style><body><nav id="top">'+''.join(f'<a href="#s{i}">{pg[0]}</a>' for i,pg in enumerate(pages,1))+'</nav>'
for i,(tag,head,sub,content) in enumerate(pages,1):
 doc+=f'<section id="s{i}"><header><span>潮汐　 /　 OKX 模拟研究</span><span>{tag}</span></header><h1>{head}</h1><small>{sub}</small>'+''.join(content)+f'<footer><span>2026.12.18　 ·　 仅模拟　 /　 USDT</span><a href="#top">{i:02}　 /　 {len(pages)}</a></footer></section>'
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',headless=True)
 page=br.new_page();page.emulate_media(media='print');page.set_content(doc+'</body></html>')
 for j in range(2):
  print(page.evaluate("""()=>[...document.querySelectorAll('section')].map((s,i)=>{let f=s.querySelector('footer'),gap=f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom;if(gap<7)s.classList.add('compact');return [i+1,Math.floor(gap)]})"""))
 (out/'OKX研究报告.html').write_text('<!doctype html>'+page.locator('html').evaluate('e=>e.outerHTML'),encoding='utf8')
 page.pdf(path=str(out/'OKX研究报告.pdf'),print_background=True,prefer_css_page_size=True)
 br.close()

