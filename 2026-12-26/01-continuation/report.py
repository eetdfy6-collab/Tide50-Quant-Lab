from pathlib import Path
import sys,csv,html,os,json,hashlib
os.chdir(Path(__file__).resolve().parent)
def csvs(n):
 with open(n+'.csv',encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]
def table(labels,rows):
 def cells(xs,t='td'):return '<tr>'+''.join('<'+t+'>'+html.escape(str(x))+'</'+t+'>' for x in xs)+'</tr>'
 return '<div class="scroll"><table><thead>'+cells(labels.split(),'th')+'</thead><tbody>'+''.join(cells(row) for row in rows)+'</tbody></table></div>'
def val(v):return f'{float(v):+.2f}'
def pct(v):return f'{float(v):.2f}%'
q={r[-1]:r for r in csvs('策略对照')}
def result(s,l,m,c='5_6_1'):
 a,b={'开发':('hist','full'),'6-11月':('hist','six'),'1-2月':('fresh','joint'),'3月':('march','holdout'),'4月':('april','holdout'),'5月':('may','holdout')}[s]
 return q[f'{a}_{b}_{l}_{m}_{c}']
def run(s,m,l=30):return result(s,l,m)
desc=['原规则，震荡等 15 分钟回踩','直接进，取消震荡额外等待','改为 5 分钟复核回踩','C 加 10 分钟延续','D 的延续要求放量且两币同向','原入场，加浮盈跟踪','原回踩，只加 10 分钟延续']
grid=[]
for m,label in zip('ABCDEFG',desc):
 r=run('开发',m)
 grid.append([m+' · '+label,r[6],r[7],pct(r[8]),val(r[9]),pct(r[11]),val(result('开发',30,m,'10_12_1')[9])])
subset=[]
for s in ['1-2月','3月','4月','5月','6-11月','开发']:
 a,g=run(s,'A'),run(s,'G')
 subset.append([s if s!='开发' else '6 月至 12/23',val(a[9]),val(g[9]),val(float(g[9])-float(a[9])),g[6],pct(g[8]),pct(g[11])])
checks=csvs('livecheck/checks')
night=csvs('同时间夜盘')
assert len(checks)==90 and len(night)==352 and sum(r[-1]=='0' for r in night)==220
assert sum(r[-1]=='小时区间中部' for r in checks)==75 and sum(float(r[10])>=3 for r in checks)==10
assert sum(int(r[11]) for r in checks)==0
months=csvs('按月开仓')
mm=[]
for i in range(1,12):
 r=[next(v for v in months if v[1]=='30' and v[2]==m and v[3]==f'2026-{i:02}') for m in 'AG']
 mm.append([str(i)+' 月',r[0][5],pct(r[0][8]),r[1][5],pct(r[1][8])])
windows=[r for r in csvs('同日启动15天') if r[0] in ('开发','5月') and r[1]=='30' and r[2] in 'ADFG']
wd=[[i[0]+' · '+i[2],i[3],i[4],'/'.join(i[5:8]),val(i[8]),val(i[9])] for i in windows]
x100=[]
for s in ['开发','6-11月','1-2月','5月']:
 for m in ('AFG' if s=='开发' else 'AG'):
  r=run(s,m,100)
  x100.append([s+' · '+m,r[6],pct(r[8]),val(r[9]),pct(r[11]),val(result(s,100,m,'10_12_1')[9])])
doc=f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>独立波段 · 开仓核对与七种规则复盘</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f5f0;color:#162f32;font:16px/1.8 -apple-system,BlinkMacSystemFont,"Microsoft YaHei",sans-serif}}
main{{max-width:970px;margin:auto;padding:24px 20px 64px}}header{{border-top:6px solid #126553;padding:28px 0 4px}}small,.note{{color:#556767;font-size:14px}}h1{{font-size:clamp(27px,5vw,39px);line-height:1.32;margin:13px 0}}h2{{font-size:22px;margin:32px 0 12px;line-height:1.4}}p{{margin:10px 0 14px}}b,strong,a{{color:#0b5e53}}
.cards{{display:grid;gap:10px;grid-template-columns:repeat(3,1fr)}}.cards div{{padding:14px 8px;text-align:center;background:#153f40;color:#fff;border-radius:10px;font-size:14px}}.cards b{{display:block;color:#bce7d1;font-size:clamp(19px,4.5vw,29px);line-height:1.4}}
.scroll{{overflow-x:auto;background:white;border-radius:9px;margin:14px 0}}table{{white-space:nowrap;width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px;line-height:1.6}}td,th{{padding:10px;text-align:right;border-bottom:1px solid #e4e9e6}}th{{background:#e1eee7}}td:first-child,th:first-child{{text-align:left}}tr:hover{{background:#eef7f4}}
summary{{cursor:pointer;font-weight:bold}}details{{padding:10px 0}}.call{{padding:14px 18px;background:#fff3db;border-left:4px solid #b57535;border-radius:4px}}code{{overflow-wrap:anywhere}}@media print{{.scroll{{overflow:visible}}table{{font-size:10px}}th,td{{padding:6px}}h2{{break-after:avoid}}tr{{break-inside:avoid}}}}
</style></head><body><main>
<header><small>潮汐研究室　/　2026.12.26　/　独立模拟户　/　北京时间</small><h1>为什么独立波段整晚没开单？</h1>
<p>程序持续采样。两种币合计 90 次检查，价格条件一次都没通过。成交量按需查询，所以云端请求数也是零。逐根回放未发现按当前规则应开而漏开的单。</p></header>
<div class="cards"><div><b>100.00 U</b>模拟权益</div><div><b>0 / 90</b>价格候选</div><div><b>62.5%</b>历史同段没开仓</div></div>
<p class="note">账户 12 月 25 日 21:04:07 启动。脱敏快照截至 26 日 08:18:13，含 675 次采样。最后一根完整 15 分钟线于 08:15 收盘。后续只读复核至 08:23:13，共 680 次，仍空仓。原多头、空头及网格账本不参与。</p>
<h2>01　第一道没有通过的条件</h2>
{table('原因 BTC ETH 合计',[[v,*[sum(r[1]==s+'USDT' and r[-1]==v for r in checks) for s in ['BTC','ETH']],sum(r[-1]==v for r in checks)] for v in ('小时区间中部','等待通道突破','波幅不足','波动异常')])}
<p>每 15 分钟评估一次，每币 45 次。用最近一根已收小时标记价在过去 24 根小时线高低区间的位置定方向。位置＝（小时收盘－区间低点）÷（区间高点－区间低点）。超过 65% 才允许找多，低于 35% 才允许找空。08:15 对应 BTC 50.49%、ETH 47.79%，都在中间。这个条件只决定方向，还要过趋势、形态和成交量检查。</p>
<p>独立拉取公开成交量后发现，10 次量比至少 3 倍，价格形态仍未过关。另做一次诊断，区间中间改用小时收盘相对 20 小时指数均线的位置定方向。只有 06:00 的 BTC 进入取量环节。波幅约 0.309%，不到 0.33%，量比 2.26 倍又不足 3 倍，不能降至 0.25% 的门槛，最终仍为零信号。这是本地假设场景。</p>
<p class="note">云端累计提示 2 次，快照未保留两次的原因，不能认定全过程零报错。当前连续失败 0，采样间断计数 0，成交量限流 0，过期 0。用云端同一份本地规则副本与 OKX 历史 15 分钟标记价、小时标记价及成交量复查，90 次均有 5 分钟内采样。历史行情不能重现当时每个网络响应。</p>
<h2>02　这种空仓时长有多常见</h2>
<p>2026 年 1 月至 12 月 23 日分五段，取每段内完整的 352 个夜间，每晚空仓重启，用相同的 21:15 至次日 08:15 共 45 个收盘时点，并观察至 08:18 这一分钟。119 晚没有价格候选，198 晚没有入场信号，220 晚最终零开仓。这三组有包含关系。没有跨段拼接，避免把跨日持仓算作新开仓。</p>
<h2>03　30 倍，七种规则在相同行情下比较</h2>
<p>主开发段为 2026 年 6 月 1 日至 12 月 23 日 10:00，不含最后时点。这段数据反复研究过，不能用来估计未来收益。所有净利单位为 USDT，起始权益 100，盈亏扣除手续费、滑点，计入资金费，不算返佣。</p>
{table('版本 开仓 胜单 净胜率 净利 回撤 双倍成本净利',grid)}
<p>预先指定的 D 比 A 多开 30 笔，净利少 4.56 U。D 中 75 笔 5 分钟回踩合计约亏 19.3 U，15 笔延续合计约赚 12.7 U。两类分别统计，不能直接当作相对 A 的收益。F 多赚 9.99 U，只有 3 笔改变了离场时点。去掉贡献最大的两个交易日的权益差后，优势变成 −0.26 U。这是账面敏感性检验，未重算后续仓位。</p>
<h2>04　保留 15 分钟回踩，只抓站稳的突破</h2>
<p>补充版 G 在前两根完整 5 分钟线都没触及突破线附近 0.25 倍平均真实波幅（ATR）、都收在突破方向，且第 10 分钟顺向位移为原 ATR 的 0 至 0.5 倍时，只给一次提前确认机会。按原规则检查执行价格，同一信号不能再做回踩。首次试验和补充试验分别锁定规则，后者只以 5 月为新增检验。</p>
{table('时段 A净利 G净利 G减A G开仓 G净胜率 G回撤',subset)}
<p class="call"><strong>保留 A，G 暂不上云。</strong> 只算六个完整月，G 少赚 5.41 U。算上 12 月前段才反超。单独测 5 月，新增 ETH 三笔全止损，分别为 7 日空单 −1.36 U、21 日空单 −1.24 U、30 日多单 −1.64 U。三笔合计 −4.24 U，计入其他单随权益变动后的仓位差，整体比 A 少 4.05 U。</p>
<p>1–2 月为 A–F 新取的较早检验，G 设计前已经看过。3 月、4 月是已看过的复查。5 月另起 100 U，只检验 A 和 G。各段分别重置，6–11 月包含在开发段内，不能把各行相加。</p>
<details open><summary>完整月份的开仓数与净胜率</summary>
{table('月份 A开仓 A净胜率 G开仓 G净胜率',mm)}
<p>按开仓月归类，同一测试段跨月持仓不重复计。A、G 都没有一个完整月达到 40 笔。开发段 G 的 40 笔主动止盈中，最低一笔净赚 4.07 U；所有主动止盈还要达到实际保证金的 80%。止损、保护退出、方向反转、超时、到期可能低于 4 U。净胜统计所有扣费后大于零的平仓。</p></details>
<h2>05　换个启动日，跑满 15 天</h2>
{table('区段与版本 窗口 盈利 胜/平/负于A 净利中位数 最差净利',wd)}
<p>每天零点独立重启。窗口互相重叠，不能当作独立样本。G 在开发段 191 个启动日中仅 60 个跑赢 A，在 5 月 17 个启动日全部落后。开发段净利高，仍可能在实际观察的 15 天内亏损。</p>
<h2>06　100 倍独立复算</h2>
{table('区段与版本 开仓 净胜率 净利 回撤 双倍成本净利',x100)}
<p>100 倍 G 在开发段最大回撤 75.47%，双倍成本后余额只剩 35.16 U。仅看单独 5 月，G 余额 42.87 U。没有根据把这套参数切换到实盘或替换云端的 30 倍模拟。下一项值得检验的是只在区间边缘发生假突破并收回时反向确认，先使用单独账本，验证前不改变现有交易。</p>
<h2>07　口径与核验</h2>
<p>共享 100 U，BTC 与 ETH 永续，全仓模拟，每笔按开仓前权益 5% 预算、按合约步长向下取整，同币不重复，最多两仓。以已收 K 线计算信号，基准至少延后 1 分钟，以成交价分钟开盘代替实际成交。单边费用 5 基点、滑点 6 基点，压力情景分别 10、12 基点。另测 3 分钟延迟和费用 6 基点配滑点 6 或 12 基点。返 60% 或 65% 仅为期末情景，详见策略对照表。回撤按分钟开收盘标记权益峰谷计，未还原逐笔冲击、订单簿深度、实际强平顺序与全程网络延迟。</p>
<p>数据来自本地已锁定行情和 <a href="https://www.okx.com/docs-v5/en/">OKX 公开接口</a>。1–2 月和 5 月分别核对逐分钟标记价、成交 OHLCV、5 分钟合成、小时预热及资金费时点。维持保证金仅为模拟压力线，参见 <a href="https://www.okx.com/zh-hans/help/frequently-issues-of-contracts-for-compulsory-liquidation">OKX 强平说明</a>。本页数字为项目计算结果。5 月是历史隔离检验，尚无未来实测能证明优势持续。</p>
<p class="note">随包包含脱敏快照、90 次逐条原因、352 晚重放、成本对照、版本差异和回测账本。650 组去重测试与 3,834 组去重窗口包括相同日期的不同假设，并非真实成交笔数。归档保留原模型指纹与改动差异，未对云端、交易账户或远端仓库写入。</p></main></body></html>"""
f=Path('独立波段复盘.html')
if '--save' in sys.argv and not f.exists():f.write_bytes(doc.encode())
assert f.read_bytes()==doc.encode() and doc.count('<table>')==6
print('PASS report',len(f.read_bytes()),hashlib.sha256(f.read_bytes()).hexdigest())
