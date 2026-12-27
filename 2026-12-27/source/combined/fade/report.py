from common import *
from html import escape
from html.parser import HTMLParser
def table(columns,body):
 def cell(v):
  if v is None or v=='':return '—'
  return f'{v:.2f}'if isinstance(v,float)else escape(str(v))
 return '<div class="wrap"><table><thead><tr>'+''.join('<th>'+s+'</th>'for s in columns.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+cell(v)+'</td>' for v in r)+'</tr>' for r in body)+'</tbody></table></div>'
def lines(name,**want):
 return [r for r in load(name) if all(r[k]==v for k,v in want.items())]
def one(n,**want):
 a=lines(n,**want);assert len(a)==1,(n,want);return a[0]
def pct(p):return f'{float(p):.2f}%'
def by(n):return {r['版本']:r for r in load(n)}
def cash(z):return f'{float(z):+.2f}'
def num(z):return float(z)if z!=''else None
Y=dict(zip(years+['四段'],['2023*','2024','2025','2026*','合计']))
def yr(g):return Y[g]
def ref(s):
 return '<div class="refs">'+''.join('<a href="'+x+('.md' if x in ['复算说明','前置识别约定','实验约定','逐笔约定','时间退出约定','机制复查','停开对照约定'] else '.csv')+'">'+x+'</a>'for x in s.split())+'</div>'
co=by('停开比较');r1=by('方案比较');r2=by('时间比较')
compare={**r1,**r2,**co}
for v in ('U','L'):
 for k in ('开单','盈利','连续期末','双倍期末','最大回撤','净胜率',*years):
  for other in [r1,r2]:near(float(other[v][k]),float(co[v][k]))
def account(keys):
 return table('方案 期末U 双倍期末U 回撤 净胜率 盈利/开单 月均',[[title,float(i['连续期末']),float(i['双倍期末']),pct(i['最大回撤']),pct(i['净胜率']),i['盈利']+'/'+i['开单'],float(i['月均'])]for k,title in keys for i in [compare[k]]])
names=[('U','U 原策略'),('UC','U 停快空'),('UG','U 先筛选'),('L','L 环境版'),('LC','L 停快空'),('LG','L 先筛选')]
def annual(keys):
 return table('独立起算 2023* 2024 2025 2026*',[[title,*[float(compare[k][g])for g in years]] for k,title in keys])
def split(v):
 return table('时段 跳过数 跳过贡献 新增数 新增贡献 共有单变化 合计变化',[[yr(r['段'])if r['段']in Y else '连续',r['跳过'],cash(r['跳过贡献']),r['新增'],cash(r['新增贡献']),cash(r['共存贡献']),cash(r['改善'])]for r in lines('停开分年',版本=v)if r['段']!='recent'])
def before(g):
 a,b=[one('前置汇总',样本='全样本',段=g,分类=v)for v in ['放行','预警']]
 return [yr(g),a['笔数'],a['下跌'],a['盈利'],num(a['等额均额']),b['笔数'],b['下跌'],num(b['等额均额'])]
def env(g):
 a=one('环境分组',段=g,分法='波幅',组='未缩');b=one('早期回升分年',段=g,状态='回升')
 c=one('环境分组',段=g,分法='全体')
 return [yr(g),c['笔数'],c['后续下跌'],c['原盈利'],a['后续下跌']+'/'+a['笔数'],b['后续下跌']+'/'+b['可判'],float(c['等额毛均']),float(c['等额成本均']),float(c['等额平均'])]
def chart(g):
 x=one('环境分组',段=g,分法='波幅',组='未缩')
 a,b=map(int,(x['后续下跌'],x['笔数']))
 return f'<div class="bar"><span>{yr(g)}</span><div><i style="width:{100*a/b:.2f}%"></i></div><b>{a} / {b}</b></div>'
def overall(g):
 b=[one('全户归因',段=g,分组=s) for s in ['全账户','ETH快速空','其余交易']]
 a,m,o=b
 near(float(a['净额合计']),float(m['净额合计'])+float(o['净额合计']))
 return [yr(g),a['笔数'],cash(a['净额合计']),m['盈利']+'/'+m['笔数'],cash(m['净额合计']),cash(o['净额合计']),float(m['等额毛均']),float(m['等额成本均'])]
hist=load('方向与退出')
bad=[i for i in hist if float(i['原净额'])<0]
dip=[i for i in bad if i['后续']=='跌'];live=[i for i in dip if not int(i['三小时内已退出'])]
assert (len(hist),len(bad),len(dip),len(live),wins(live,'延至三小时净额'))==(69,47,8,7,5)
assert len(load('市场下破样本'))==2732 and len(load('前置判定'))==76
a=one('判定汇总',段='四段',规则='A')
u=one('时间判定汇总',段='四段',版本='UJ')
bd=one('缺档边界',段='四段');flow=one('订单流汇总',段='四段',规则='退出');assert flow['命中']==bd['触发']
vol=lines('量价四组',段='四段')
q=load('分笔来源');tape=load('订单流明细');p=load('量价对账')
assert all(float(i['价格最大偏差'])<=1e-7 and abs(float(i['量差']))<=1e-6 for i in p)
def annual_flow(r):
 x=one('订单流汇总',段=r['段'],规则='退出')
 return [yr(r['段']),r['量价通过']+'/'+r['可判'],r['触发'],x['其中亏'],r['缺档可能触发'],cash(r['同仓差']),cash(r['同仓差下界']),cash(r['同仓差上界'])]
def money(n):
 z=one('停开集中度',版本=n);return [n,cash(z['变化']),z['贡献最大日'],cash(z['该日变化']),cash(z['剔除当日账面差额'])]
def note22(n):
 a=[r for r in load('额外账户')+load('额外时间账户')+load('额外停开账户')if r['n']==n and r['g']=='early22'];assert a
 return float(a[0]['eq'])
def small(n):
 r=co[n]
 return [n,float(r['近期']),float(r['额外全段']),r['清洁盈利段']+'/6',r['最多'],r['达40月']+'/23']
yes=lines('额外原单对照',g='winter',n='U')
assert len(yes)==7 and not any(r['A']=='1' for r in yes)
top=one('七笔预警',signal='2025-04-07 11:45')
assert int(a['预警'])==7 and int(u['触发'])==18
check=one('跨年分解',分法='波幅')
style="""*{box-sizing:border-box}body{margin:0;color:#1a3344;background:#f0f4f6;font:16px/1.8 system-ui,'Microsoft YaHei',sans-serif}main{max-width:1010px;margin:auto;padding:24px}header,section{background:white;border-radius:14px;padding:25px 32px;margin-bottom:18px}header{background:#102f43;color:white}header a{color:#b0ede5}small,.sub{font-size:14px;color:#536b79}header small{color:#acdfdb}h1,h2{line-height:1.34;letter-spacing:.01em}h1{font-size:clamp(25px,4vw,37px);margin:16px 0}h2{margin-top:0;font-size:23px}h3{font-size:18px;margin:22px 0 8px}p{margin:10px 0 15px}.wrap{max-width:100%;overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap;font-size:14px}td,th{padding:9px 10px;text-align:right;border-bottom:1px solid #d6e1e6}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:white;font-weight:600}th,th:first-child{background:#e7f3f2;color:#145e60}.warn{background:#fff3dc;border-left:4px solid #d08423;padding:12px 16px;border-radius:3px}.refs{display:flex;gap:7px;flex-wrap:wrap;margin-top:15px}a{color:#00695e;text-underline-offset:4px}.refs a{font-size:14px;background:#eef6f6;border-radius:5px;padding:3px 9px;text-decoration:none}.bar{display:grid;grid-template-columns:60px auto 65px;align-items:center;gap:12px;font:15px/2.2 system-ui}.bar div{height:13px;border-radius:4px;background:#e5eff2}.bar i{display:block;height:100%;background:#0e8277;border-radius:4px}.bar b{text-align:right}nav{display:flex;gap:17px;flex-wrap:wrap;font-size:14px}@media(max-width:650px){main{padding:8px}section,header{padding:17px 15px}h2{font-size:20px}body{font-size:15px}td,th{padding:7px}nav{gap:12px}}@media print{body,main{background:white;padding:0;color:black;font-size:11pt}header,section{color:black;border-radius:0;padding:0}header small,header a{color:#275165}.wrap{overflow:visible}table{font-size:8pt}td,th{padding:4px}tr,table,h2,h3{break-inside:avoid}h2,h3{break-after:avoid}.refs,nav{display:none}}"""
leave_note="U 筛选的改善从 28.71 U 缩到 2.65 U。去掉这一日后，筛选最大回撤 58.68%，反而高于基准 56.29%。L 筛选剔除自身最有利日后仍多 203.82 U，双倍成本多 90.20 U，值得保留为后续观察对象。选择日期本身用到了事后信息，这只检验单日依赖。后缀 2 为双倍成本。"
doc=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ETH 跌破前低后，还会跌吗？</title><style>{style}</style></head><body><main>
<header><small>历史模拟研究　/　2026 年 12 月 27 日　/　北京时间</small>
<h1>ETH 跌破前低后，还会跌吗？</h1>
<p>2025 年，波动未缩小的 13 笔快速空单里，9 笔随后继续跌。到 2026 年前 11 个月，同样筛出的 11 笔里，0 笔继续跌。只看波动大小，区分不了延续和反弹。</p>
<nav><a href="#cause">年度归因</a><a href="#before">开仓前识别</a><a href="#ledger">账户回放</a><a href="#exit">退出时机</a><a href="#flow">逐笔成交</a><a href="#audit">自查</a></nav></header>
<section><h2>研究结论</h2>
<p><b>保留现状，新规则不投入运行。</b> 过去 30 天的下跌延续率能过滤一些亏损，但也会漏掉大盈利。以 U 为例，2026 年放行的 3 笔快空全部亏损，账户改善来自少开和后续交易改变。2025 年筛选后账户反而少了 27.03 U。</p>
<p>值得继续跟踪的现象是卖出量占多数，价格却跌不下去。四段中已核对的 {flow['命中']} 笔预警里有 {flow['其中亏']} 笔最终亏损，但立即退出只有 {flow['少亏']} 笔改善。2025 年单独看，提前退出还会多亏 5.89 U。仅作观察，不据此下单。</p>
<p class="warn">以下金额为研究账户历史模拟，均从 100 U 独立起算。收益不代表云端余额。没有连接交易账户，也没有改动现有模拟盘。当前所有新增方案均未同时达到净胜率 75% 和每月多空合计至少 40 单。</p></section>
<section id="cause"><h2>01　哪些单子拖累了账户</h2>
<p>主对照 U 含 BTC 和 ETH 多空交易。快速空指 ETH 跌破前低后直接追随的空单，普通突破、回踩和其他方向留在其余交易。表中净额按当时实际模拟仓位计算，最后两列按每笔 5 U 保证金等额折算。</p>
{table('时段 总单 全户净额 快空赢/总 快空净额 其余净额 快空毛均 快空成本均',[overall(g) for g in years])}
<p class="sub">* 2023 年取 1 月 5 日至 12 月 30 日，2026 年取 1 月至 11 月，其他为全年。2023 年两类都亏，即使完全停开快空，账户仍亏。2026 年其余交易赚 56.47 U，快空亏 34.13 U，全户仍赚 22.34 U。两年的天数也不同。</p>
<p>2025 至 2026 两段，全户净利润相差 81.43 U。其中，快空贡献从 +39.92 U 降至 −34.13 U，相差 74.05 U。此处按各自账本对账，不能把 74.05 U 当成停开后一定能挽回的钱。开仓释放的资金会改变后续手数和机会。</p>
<h3>原有退出后，剩下的单子发生了什么</h3>
<p>四段 U 共 76 笔快速空，已有 7 笔在第 6 分钟或更早离场。以下 69 笔在第 6 分钟后仍持有。用信号后第 180 分钟标记开盘价低于第 6 分钟来定义“续跌”。这个事后方向和能否赚钱分开统计。</p>
{table('时段 样本 续跌 盈利 未缩时续跌 回升后续跌 等额毛均 成本均 净均',[env(g)for g in Y])}
<h3>波动未缩小时的续跌比例</h3>{''.join(chart(g) for g in years)}
<p>“未缩”取最近 24 小时振幅不小于前 3 个 24 小时振幅的中位数。“回升”指第 5 分钟收盘和第 6 分钟标记开盘均不低于信号收盘。只看回升也不稳，2025 年有 10/13 笔再跌，2026 年只有 1/9。</p>
<p>按振幅是否缩小分组后，同组内平均表现变化贡献 {cash(check['同组表现变化'])} U，两组交易占比变化只贡献 {cash(check['组别占比变化'])} U，合计每笔 {cash(check['单笔变化'])} U。按未四舍五入数计算。手续费、滑点、资金费合计每笔约 1.09 至 1.10 U，无法解释这么大的差距。只能定位到同一类形态的后续方向改变，宏观成因仍无法确定。</p>
<p>69 笔有 47 笔亏损，其中 39 笔在第 180 分钟价格比第 6 分钟更高。余下 8 笔虽续跌仍亏，其中 7 笔到第 180 分钟仍未平仓，这 7 笔中有 5 笔当时按模拟成交价扣成本仍有利润，最后却由止损或超时退出。方向错误和利润回吐都存在，放宽止损缺乏依据。</p>
{ref('全户归因 环境分组 跨年分解 环境逐单 方向与退出 早期回升分年 机制复查')}</section>
<section id="before"><h2>02　开仓前，能否认出容易反弹的行情</h2>
<p>先从 ETH 连续的 15 分钟标记价提取 2,732 个跌破前 20 根最低价的事件，相邻入样至少隔 3 小时。每笔交易只查信号之前 30 天，且观察已经结束的样本。若至少 10 次且过半续跌就放行，否则预警。不足 10 次在回放中沿用原策略。四个年段 U 的 76 笔均有足够历史。</p>
{table('时段 放行 续跌 盈利 放行净均 预警 续跌 预警净均',[before(g)for g in Y])}
<p>表内是原 76 笔的方向与每笔 5 U 等额结果。13 笔放行中只有 5 笔盈利，其余 63 笔中仍有 17 笔盈利。2023 年全部预警，无法对比放行组。2026 年放行 3 笔反而全部亏，平均每笔亏 5.55 U。这个信号没有通过逐年复核。</p>
<p class="sub">逐年重置观察历史。连续账户只在起始时重置，跨年不清空。独立脚本逐根读 15 分钟线，当次信号先判断，再登记当时刚结束的历史观察，复核了全部 76 次历史计数、结果及分类。该规则为看过数据后提出，依然有选择偏差。</p>
{ref('前置识别约定 市场下破样本 前置判定 前置汇总 停开对照约定')}</section>
<section id="ledger"><h2>03　直接停开、先筛选，哪个更好</h2>
<p>U 是本轮使用的研究基线。L 沿用同一策略，再排除两币过去 96 小时一致逆向、或本币 24 小时振幅缩小的机会。“停快空”完全取消 ETH 直接快速空。“先筛选”仅在这类入场前检查过去 30 天的续跌比例。</p>
{annual(names)}
<h3>2025 年 1 月至 2026 年 11 月，连续 699 天</h3>
{account(names)}
<p>单看 L 叠加筛选，期末 {float(co['LG']['连续期末']):.2f} U，双倍成本 {float(co['LG']['双倍期末']):.2f} U，仍有 {pct(co['LG']['最大回撤'])} 的最大回撤。它只做了 {co['LG']['开单']} 笔，月均 {float(co['LG']['月均']):.2f} 笔。2023 年的余额只有 {float(co['LG']['y23']):.2f} U。连续段只覆盖两个表现较好的年段，不能凭这个高余额选版本。</p>
<h3>为什么即使筛选后仍开错，余额也会上升</h3>
<p>下表按原信号、形态、币种、方向和类型配对，展示 U 加筛选相对 U 的净额变化。跳过贡献等于被跳过交易原净额的相反数。新增贡献为后来才有机会开的单。共有单变化含手数和成交时间变化。</p>
{split('UG')}
<details><summary>展开 L 加筛选的换单分解和大额日期检查</summary>{split('LG')}
{table('版本 余额变化 最大贡献日 当日变化 扣除此日差额',[money(n)for n in ['UG','UG2','LG','LG2']])}
<p class="sub">扣除单日仅为账面差额，未重新计算复利。后缀 2 为双倍成本。完整逐笔与日期见下方文件。</p></details>
{ref('停开比较 停开分年 停开分解 停开集中度 停开连续月末 停开换单 停开核验 停开交易 停开账户')}</section>
<section id="leave"><h2>04　去掉最有利的一天，重新跑账户</h2>
<p>按同一信号日汇总两账户的差额，挑出筛选版比对应基准多赚最多的一天。两边都删除这天的新信号，之前开的仓位继续管理，随后按每次权益重算手数。这比只从账面减掉当天差额更接近一次完整的缺席测试。</p>
{table('对照 剔除信号日 原改善 重跑基准 重跑筛选 重跑改善',[[r['基准'],r['排除信号日'],cash(r['原改善']),float(r['重跑基准']),float(r['重跑筛选']),cash(r['重跑改善'])]for r in load('剔除单日复跑')])}
<p>{leave_note}</p>{ref('剔除单日复跑 停开集中度')}</section>
<section id="exit"><h2>05　开仓后早退能少亏多少</h2>
<p>把前 20 根完整 15 分钟标记低点的最小值记为 E，信号收盘记为 C。旧版在信号后第 5 分钟收盘和第 6 分钟开盘都收回 E 时优先退出。新增半程线 H = (E + C) ÷ 2。</p>
<p>半程退出 A 要求这两个价格均达到 H，前 5 个分钟中至少 3 个收在 H 或以上，这些分钟的成交量至少占一半，此时模拟退出净额非正。延后入场 B 则要求两价都低于 H，至少 3 分钟收在 H 下且量占比严格超过一半，原有的限价差和漂移检查仍需通过。</p>
{account([('U','原策略'),('UP','仅半程价'),('UA','半程退出'),('UD','晚 1 分退出'),('UB','延后开仓'),('UH','1 小时查'),('UJ','3 小时查'),('UX','3 小时晚 1 分'),('UK','6 小时查'),('L','环境版'),('LA','L 半程退'),('LB','L 延后开'),('LJ','L 查 3 小时')])}
<h3>量能条件为何没挡住假突破</h3>
<p>69 笔中，按分钟收盘位置统计，时长、成交量、两者一起用都筛出了同样 7 笔。5 笔原本亏损，漏 42 笔，2 笔原本盈利。7 笔里有 6 笔后续还在跌。按原手数合计从 {cash(a['原净额'])} U 变为 {cash(a['预警净额'])} U，差 {cash(a['同仓变化'])} U。5 U 等额差 {cash(a['折算变化'])} U，按信号日重采样 95% 区间 [{cash(a['区间低'])}, {cash(a['区间高'])}] U。7 个交易日不足以支持精确估计。</p>
{table('信号 原退出 原净额 提前退 变化',[[r['signal'],r['why'],cash(r['net']),cash(r['六分净额']),cash(r['同仓差'])]for r in load('七笔预警')])}
<p>以 2025 年 4 月 7 日为例，提前退出将错过这批里最大的一笔盈利。连续账户 UA 相对 U 的变化为预警平仓 −17.06 U，新增单 +3.23 U，同进同出但手数变化 −14.54 U。总计 −28.37 U。</p>
<h3>信号出现 3 小时再看一次</h3>
<p>信号满 180 分钟的标记收盘和下一分钟执行时的标记开盘都不低于空单入场价，且按成交价扣费后仍净亏，才退出。原止损等先执行。只检查一次，无须连续亏满 3 小时。1 小时、6 小时分别用同样算法。延迟版决策后再推迟 1 分钟成交。</p>
{annual([('U','原策略'),('UH','1 小时'),('UJ','3 小时'),('UK','6 小时'),('L','环境版'),('LJ','L 查 3 小时')])}
<p>四段 U 中 36 笔能检查，触发 {u['触发']} 笔，原亏 {u['触发原亏']} 笔，提前退出实际改善 {u['改善']} 笔。5 U 等额差额 {cash(u['等额变化'])} U，按日重采样区间 [{cash(u['区间低'])}, {cash(u['区间高'])}] U。连续段 U 改善 9.45 U，双倍成本反少 5.36 U。L 的常规与双倍期末都下降。这项是看到三小时结果后追加的检验。</p>
{ref('实验约定 方案比较 判定汇总 原单对照 七笔预警 换单影响 时间退出约定 时间比较 时间判定汇总 时间变化分解 时间原单')}</section>
<section id="flow"><h2>06　卖出量占多数，价格却没继续跌</h2>
<p>对照同一批原始快空。先要求第 5 分钟标记收盘与第 6 分钟标记开盘均不低于信号收盘，再要求前 5 分钟逐笔卖出张数大于买入张数。只计算仍在持仓且退出净额非正的信号。表中变化为按原手数立刻退出相对原单的差额，正值代表改善。</p>
{table('时段 对账/可判 预警 原亏 待定 同仓变化 下界 上界',[annual_flow(r)for r in load('缺档边界')])}
<p>新增公开数据含 60 天的 65 个五分钟片段，共 2,439,379 条成交。包括另列近期和旧规则已离场的片段。四段 69 笔里有 61 笔通过逐分钟量价核对，缺档 8 笔均不满足价格条件。38 笔满足回升条件的交易已全部核对，故本条联合预警的上下界相同。不能把 61 笔当作完整随机样本来推断只看卖出量的效果。</p>
{table('四段已对账组 笔数 原赢 续涨 原等额均 可退 退后变化',[[r['组'],r['笔数'],r['其中盈利'],r['后续反弹'],float(r['原等额均']),r['可退'],cash(r['同仓变化'])] for r in vol])}
<p>10 笔中有 9 笔亏损，占 47 笔亏损的 19.1%。按原手数早退合计少亏 14.11 U。2025 年两笔都因早退变差。2026 年两笔中只有一笔改善。2025 年 4 月 7 日 11:45 的大赢家，卖出量占比只有 44.47%，避开了这一误判。单列的 12 月 3 日预警若早退少亏 6.62 U，只有一笔。</p>
<p>“其他”表示不满足回升。量按日包 side 分组，暂用<a href="https://www.okx.com/docs-v5/en/">OKX 公开成交接口的说明</a>解释主动方，日包该字段的含义未单独证实。<a href="https://education.tradingriot.com/auction-market-theory">市场拍卖理论</a>提供观察价格是否接受新低的思路。看不到挂单队列、撤单和补单，不能据此认定有人吸收。逐笔部分只做原单诊断，未改写账户订单。</p>
{ref('逐笔约定 分笔来源 订单流明细 量价对账 量价四组 订单流汇总 缺档边界')}</section>
<section id="audit"><h2>07　证据的边界与自查</h2>
{table('版本 近期25天 额外60天 清洁盈利段 连续月最多 达40月数',[small(n)for n,_ in names])}
<p>近期取 2026 年 12 月 1 日至 25 日。另看 12 月 26 日 20 时至 27 日 18 时，22 小时无交易。早期对照取 2022 年 6 月 9 日至 8 月 8 日零点前，每币各有 153 个成交量为零的分钟，BTC 和 ETH 的五分钟聚合成交量分别有 3 和 2 处不符。60 天整段只作诊断。排除异常日和前 100 小时不合格的交易日后，只有 6 段共 20 天，基准 7 笔快空，半程规则零触发。短段也无法充分预热 30 天识别。</p>
<p>2022 年段最初留给五分钟规则，之后已查看，不能再当作新假设的独立样本。2023 至 2026 年也经历了多轮研究。各年段、连续账户、独立月份及短段有重叠，禁止累加。重复回放的账本行数不等于独立样本数。</p>
<p><b>静态规则</b>　单户 100 U，BTC 与 ETH 永续，100 倍全仓，每笔按进场前权益的 5% 作保证金，向下取整，最多两仓，同币单向。初始止损距离为两倍平均真实波幅除参考价，限制在 0.8% 至 2%。止盈距离两倍止损距离，主动止盈须净额至少为 4 U 与保证金 80% 二者的较大值。最长持仓 12 小时，另有保护退出。手续费每边 0.05%，滑点每边 0.06%，计历史资金费。双倍只翻手续费和滑点，全程不计返佣。</p>
<p><b>实测范围</b>　按分钟标记价与可用成交价回放，成交和判断有时使用同一分钟开盘价，另测部分动作延迟一分钟。没有完整模拟盘口成交、交易所强平或价格跳空。账本由 Python 复核，三套引擎的旧窗口各与前序 224 个基线账户、4,003 条交易逐项对照。同一信号前后观察独立检查。压缩包含数据、代码、差异、清单和复核命令。</p>
<p><b>下一轮验证</b>　冻结前置延续率与卖多未跌两个假设，在此后未看过的交易中先记录预警，不改变入场和持仓。按时间段分别比较后续方向、预警漏报、误退利润、双倍成本和每月开单数。保留不触发组作为对照，避免只盯命中案例。当前没有验证稳定跨年获利的依据。</p>
{ref('复算说明 账户 交易 额外账户 额外停开账户 连续月末 同信号变化 时间交易')}</section>
</main></body></html>"""
class Audit(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.refs=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id' in d:self.ids.append(d['id'])
  if tag=='a':self.refs.append(d['href'])
parser=Audit();parser.feed(doc);parser.close()
assert len(parser.ids)==len(set(parser.ids))
for k in parser.refs:
 if k.startswith('#'):assert k[1:]in parser.ids
 elif not k.startswith('https://'):assert (folder/k).is_file(),k
assert len(p)==310 and int(sum(int(i['笔数'] or 0)for i in tape))==2439379 and len(q)==60
assert bd['缺档可能触发']=='0' and flow['命中']=='10' and flow['其中亏']=='9'
save('ETH破位识别.html',doc.encode('utf8'))
print('PASS report',len(doc.encode('utf8')),len(parser.refs),'links')
