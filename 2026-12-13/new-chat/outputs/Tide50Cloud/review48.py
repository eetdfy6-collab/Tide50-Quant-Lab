"""Local reporting only. Read the paper snapshot without contacting the Worker."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import json

folder = Path(__file__).resolve().parent / 'cloud-report-v4'
PERIOD = 48 * 3600000
SLIP = .0006  # Same one-way fill adjustment as engine.mjs, version 20261220-v4.
BEIJING = timezone(timedelta(hours=8))

def fmt(ms):
    return datetime.fromtimestamp(ms / 1000, BEIJING).strftime('%m-%d %H:%M:%S')

def _periods(d, baseline):
    assert d['mode'] == 'paper' and d['version'] == 'tide50-paper-20261220-v4'
    assert d['swing']['model'] == 'trend-break-pull-v1'
    start, last = baseline['since'], d.get('finished', d['last'])
    assert last >= start
    active = (last - start) // PERIOD
    cutoff = min(start + (active + 1) * PERIOD, d['end'])
    marker = '已结算。' if d['complete'] else f'已满 {active} 个 48 小时窗口，本段截至 {fmt(cutoff)}。'
    lines = [
        '# 双向波段 · 每 48 小时复核', '',
        f'北京时间 {fmt(start)} 起，最近数据 {fmt(last)}。{marker}',
        '',
        '入场延迟按信号收盘至模拟开仓计算，包含调度等待与价格偏离等待。按入场类型和实际平仓时间分组，每段含起点、不含下一段起点。净额已计手续费、滑点和估算资金费。滑点按单边 0.06% 从模拟成交价反推。未平仓的费用和浮盈亏计入权益，待平仓后再计入分组净额。'
    ]
    if baseline is d['swing'] and d.get('volumeStats'):
        v = d['volumeStats']
        lines += ['', f"自 {fmt(v['since'])} 开始统计成交量请求。候选 {v['candidates']} 次，请求 {v['requests']} 次，有效 {v['valid']} 次，限流 {v['limited']} 次，过期 {v['expired']} 次。"
                  + ('尚无取量请求，无法判断接口恢复情况。' if not v['requests'] else '')]
    if baseline is d.get('update23') and d.get('volume23'):
        v=d['volume23']
        pending_count=v['candidates']-v['valid']-v['expired']
        limited=v['history']['limited']+v['recent']['limited']
        rate=f"{v['valid']/v['candidates']:.1%}" if v['candidates'] else '暂无样本'
        probe=v.get('probe',{})
        state='已取回连续收盘量' if probe.get('ok') else probe.get('error','未执行')
        lines += ['', f"12 月 23 日更新后候选 {v['candidates']} 次，有效 {v['valid']} 次（{rate}），其中备用接口成功 {v['fallback']} 次、耗时至少一分钟 {v['late']} 次、量比不足 {v['blocked']} 次。待确认 {pending_count} 次，过期 {v['expired']} 次，限流请求 {limited} 次。独立诊断不计入这些指标，最近诊断结果为 {state}。"]
    signal = fmt(d['signalClose']) if d.get('signalClose') else '待更新'
    lines += ['', f"最近完整收盘 {signal}，本轮累计异常 {d['issues']} 次，超过 150 秒的间隔 {len(d['gaps'])} 次。{d.get('message') or ''}"]
    for k, tag in [('long', '只做多'), ('short', '只做空')]:
        a = d['accounts'][k]
        pending, bins = {}, defaultdict(list)
        peak, entries, nominal = defaultdict(int), defaultdict(int), defaultdict(float)
        latencies = defaultdict(list)
        cursor = -1
        # The engine records exits before entries at a shared timestamp.
        for row in a['ledger']:
            t, symbol, action, qty, px, fee, fund, net, reason = row[:9]
            j = (t-start) // PERIOD
            assert t <= last and j >= cursor
            while cursor < j:
                cursor += 1
                peak[cursor] = len(pending)
                nominal[cursor] = sum(r[9] for r in pending.values())
            if net is None:
                assert symbol not in pending
                pending[symbol] = row
                if j >= 0:
                    entries[j] += 1
                    if len(row)>12 and row[12] is not None:
                        latencies[j].append((t-row[12])/1000)
                    peak[j] = max(peak[j], len(pending))
                    nominal[j] = max(nominal[j],sum(r[9] for r in pending.values()))
                continue
            entry = pending.pop(symbol)
            assert entry[3] == qty and t >= entry[0]
            if j < 0:
                continue
            name = '改版前' if entry[0] <= start else ('回踩' if '首次回踩' in entry[8] else '突破')
            side = 1 if qty > 0 else -1
            slip = abs(qty) * SLIP * (entry[4]/(1+side*SLIP) + px/(1-side*SLIP))
            bins[j, name].append((net, fee+entry[5], fund, slip, reason))
        assert set(pending) == set(a['positions'])
        for j in range(cursor+1, active+1):
            peak[j] = len(pending)
            nominal[j] = sum(r[9] for r in pending.values())
        change = a['eq'] - baseline['before'][k]['eq']
        lines += ['', f'## {tag}', '',
                  f"权益 {a['eq']:.4f} U，改版以来 {change:+.4f} U，本轮最大回撤 {a['dd']:.2%}，在仓 {len(pending)} 笔。", '',
                  '| 起点 | 类型 | 平仓 | 净胜率 | 平均净额 U | 总净额 U | 手续费 U | 滑点 U | 资金费 U |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---:|']
        for j in range(active+1):
            for name in ['突破', '回踩', '改版前']:
                z = bins[j, name]
                if not z and name == '改版前':
                    continue
                n = len(z)
                net = sum(x[0] for x in z)
                vals = f'{sum(x[0]>0 for x in z)/n:.1%} | {net/n:+.4f}' if n else '— | —'
                lines.append(f'| {fmt(start+j*PERIOD)} | {name} | {n} | {vals} | {net:+.4f} | {sum(x[1] for x in z):.4f} | {sum(x[3] for x in z):.4f} | {sum(x[2] for x in z):+.4f} |')
        lines += ['', '| 起点 | 开仓 | 最多同时持仓 | 峰值开仓名义额 U | 移动止损净亏笔数 | 延迟至少 60 秒开仓 | 最长入场延迟 |',
                  '|---|---:|---:|---:|---:|---:|---:|']
        for j in range(active+1):
            loss = sum(x[4]=='移动止损' and x[0]<0 for (i,_),z in bins.items() if i==j for x in z)
            lag = latencies[j]
            delay = f'{sum(x>=60 for x in lag)} | {max(lag):.1f} 秒' if lag else '— | —'
            lines.append(f"| {fmt(start+j*PERIOD)} | {entries[j]} | {peak[j]} | {nominal[j]} | {loss} | {delay} |")
        for symbol, entry in pending.items():
            floating = entry[3] * (d['quotes'][symbol]['price']-entry[4])
            lines += ['', f'- {symbol} · {entry[8]} · 标记价浮盈亏 {floating:+.4f} U']
    return lines

def review(d):
    lines = _periods(d, d['swing'])
    if d.get('update23'):
        newer = _periods(d, d['update23'])
        newer[0] = '# 12 月 23 日新版独立复核'
        lines += ['', '---', ''] + newer
        lines += ['', '上方第一组沿用原起点，涵盖更新前后。第二组从本次更新重新划分 48 小时窗口。最大回撤和异常计数沿用全轮口径。']
    return '\n'.join(lines)+'\n' 

if __name__ == '__main__':
    rendered = review(json.loads((folder/'snapshot.json').read_text(encoding='utf8')))
    (folder/'每两天复核.md').write_text(rendered, encoding='utf8')
    print(rendered)
