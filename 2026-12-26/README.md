# 潮汐 · 2026 年 12 月 26 日

当日归档覆盖十组历史研究，并保留独立模拟户从 30 倍到 100 倍的迁移和测试。模拟本金 100 U，每笔按开仓前权益 5% 预算保证金。原模拟本金、观察期、已持仓位和旧记录均按当时规则保留。

[查看杠杆迁移](11-migration/README.md) · [12 月 27 日研究与修复](../2026-12-27/README.md) · [最新独立模拟程序](../2026-12-27/05-paper15/README.md)

## 十组研究

| 研究 | 结果 | 说明 | 离线核验脚本 |
|---|---|---|---|
| [01 · 回踩与延续](01-continuation/) | [查看结果](01-continuation/独立波段复盘.html) | [方法与数据](01-continuation/离线核验.md) | \`verify.py\` |
| [02 · 100 倍震荡研究](02-range/) | [查看结果](02-range/results/100倍独立波段复核.html) | [方法与数据](02-range/读我.md) | \`check.py\` |
| [03 · 确认与成交价格](03-execution/) | [查看结果](03-execution/reports/100倍波段研究.html) | [方法与数据](03-execution/阅读与复算.md) | \`check.py\` |
| [04 · 二次试探](04-reentry/) | [查看结果](04-reentry/reports/二次试探研究.html) | [方法与数据](04-reentry/补充说明.md) | \`verify.py\` |
| [05 · 成交与回踩](05-retest/) | [查看结果](05-retest/reports/100倍成交与回踩研究.html) | [方法与数据](05-retest/阅读与复算.md) | \`verify.py\` |
| [06 · 行情切换](06-regime/) | [查看结果](06-regime/reports/行情切换研究.html) | [方法与数据](06-regime/研究说明.md) | \`verify.py\` |
| [07 · 四项 P0 复核](07-priorities/) | [查看结果](07-priorities/reports/四项P0研究.html) | [方法与数据](07-priorities/复算说明.md) | \`verify.py\` |
| [08 · 震荡与同向风险](08-overlap/) | [查看结果](08-overlap/reports/震荡与双币复核.html) | [方法与数据](08-overlap/复算说明.md) | \`verify.py\` |
| [09 · 行情识别](09-state/) | [查看结果](09-state/results/行情识别复核.html) | [方法与数据](09-state/复算说明.md) | \`verify.py\` |
| [10 · 订单流与持仓量](10-flow/) | [查看结果](10-flow/results/订单流与持仓量复核.html) | [方法与数据](10-flow/复算说明.md) | \`verify.py\` |

各目录保留独立的输入、普通与压力测试结果、脚本和校验文件。请在目标目录中运行表内脚本，例如 \`python -B -X utf8 verify.py\`。部分复算需要 Node.js 24、NumPy 或离线浏览器测试环境。HTML 文件请先下载并在浏览器打开。原说明里的历史 ZIP 名称对应原始工作副本，公开版已按表拆入目录，直接在对应目录查看和核验即可。

同一历史机会可能在多个版本、周期和成本情形中反复出现，不能累计为独立交易或真实账户收益。研究未接入真实资金。
