# 潮汐 50 U · 2026 年 12 月 31 日研究

日期使用北京时间。这里汇总五项策略和执行研究，以及一项影子盘采集工作。
沿用 [50 U 纯空基准](../2026-12-29/README.md)。历史回放、逐笔成交代理和实时影子观察分别解读。

| 研究 | 结论及核验边界 |
| --- | --- |
| [降低止损成交损失](01-stop-execution/研究报告.md) | 保留原技术止损线，下一步重点验证触发到成交的延迟。本报告沿用 12 月 30 日标注，实际归档跨到 12 月 31 日零点。 |
| [同一批止损高频对照](02-stop-high-frequency/研究报告.md) | 85 笔初始止损逐笔对齐，19 笔具备通过校验的 OKX 毫秒成交。缺少逐笔标记价与历史盘口，不能据此判定真实触发毫秒或可成交价格。 |
| [纯空初始止损宽度](03-stop-width/研究报告.md) | 继续使用 2 ATR 和 0.8%–2.0% 的距离限制。测试中的固定候选未通过事先设定的选择条件。 |
| [BTC 收回撤销复核](04-btc-cancel/研究报告.md) | 继续用 0.8% 反弹门槛和 60 分钟有效期。一次及两次收回候选未取得足以替换基准的证据。 |
| [ETH 快跌入场确认](05-eth-fast-entry/研究报告.md) | 保留快速跌破直接入场及第 6 分钟的原退出规则。两组守线交易与相同时点的纯延迟交易逐笔相同。 |
| [独立影子盘秒级采集](06-shadow-seconds/采集与核验说明.md) | 仅在候选入场或持仓时按币种留存秒级明细。预检通过，空闲时没有明细，真实活跃窗口首次入库待核实。 |

## 下载与复算

- 止损成交损失 [复算包](01-stop-execution/replay.zip) · [文件校验](01-stop-execution/bundle-files.csv)
- 同批高频对照 [公开复核说明](02-stop-high-frequency/复算说明.md) · [复算包](02-stop-high-frequency/replay.zip) · [文件校验](02-stop-high-frequency/bundle-files.csv)
- 初始止损宽度 [复算说明](03-stop-width/复算说明.md) · [复算包](03-stop-width/replay.zip) · [文件校验](03-stop-width/bundle-files.csv)
- BTC 收回撤销 [复算说明](04-btc-cancel/复算说明.md) · [复算包](04-btc-cancel/replay.zip) · [文件校验](04-btc-cancel/bundle-files.csv)
- ETH 快跌确认 [复算说明](05-eth-fast-entry/复算说明.md) · [复算包](05-eth-fast-entry/replay.zip) · [文件校验](05-eth-fast-entry/bundle-files.csv)
- 秒级采集 [脱敏核验摘要](06-shadow-seconds/verification.json) · [聚合与过滤源码](06-shadow-seconds/tape.mjs) · [Worker 源码](06-shadow-seconds/worker.mjs) · [测试](06-shadow-seconds/复算说明.md)

每项研究子目录另有可直接浏览的结果表。大体积分钟行情缓存、毫秒原始逐笔切片、
账户及部署配置、云端地址、运行日志和访问凭证均未随本次公开归档。
从保存账本重做结果表与从原始行情完整重跑所需的数据不同，请参照各自说明。
