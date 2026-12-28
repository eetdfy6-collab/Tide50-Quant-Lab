# 潮汐研究归档 · 2026 年 12 月 28 日

[下载报告和表格](https://github.com/eetdfy6-collab/Tide50-Quant-Lab/releases/download/research-20261228/Tide50-Reports-20261228.zip) · [下载完整复算包](https://github.com/eetdfy6-collab/Tide50-Quant-Lab/releases/download/research-20261228/Tide50-Research-20261228.zip) · [发布说明与校验值](https://github.com/eetdfy6-collab/Tide50-Quant-Lab/releases/tag/research-20261228)

本次归档覆盖两笔模拟止损、两轮核心机制检验、50 USDT 月度实验和独立影子程序。研究到这里暂停。所有金额来自历史模拟或纸面账户，未验证真实订单成交。

## 从哪里看起

| 主题 | 直接查看 | 口径 |
| --- | --- | --- |
| 研究顺序 | [17 项优先级](潮汐模拟盘交易机制研究优先级.csv) · [Excel 原表](潮汐模拟盘交易机制研究优先级.xlsx) | 先处理 7 项核心机制，保留外围问题 |
| 新旧版对照 | [总体与方向拆分](comparison/comparison.csv) · [滚动窗口](comparison/windows-summary.csv) | 100 U 基准，单独保留对照模型和差异补丁 |
| 两笔止损 | [成交与损益](01-stops/损益拆分.csv) · [逐分钟记录](01-stops/逐分钟复盘.csv) · [报告](01-stops/两笔止损复盘.html) | 区分模拟成交与行情回放 |
| 第一轮核心检验 | [对照](02-core/comparison.csv) · [报告](02-core/潮汐核心机制优化-第一轮.html) | 入场时间、止损穿价、信号与仓位 |
| 第二轮核心检验 | [汇总](03-core/summary.csv) · [报告](03-core/潮汐核心优化-第二轮.html) | 22 组规则、2 档成本、9 个区间 |
| 50 U 独立月份 | [原规则](outputs/50U独立月度模拟-LGguard.csv) · [7 版对照](outputs/50U翻倍测试-7版汇总.csv) · [信号与退出](review/50U月度翻倍研究-信号与退出.html) | 每月从 50 U 空仓开始，零交易月计入均值 |
| 成本与稳定性 | [成本敏感性](review/验证-成本敏感性.csv) · [利润集中度](review/验证-利润集中度.csv) · [滚动前向](review/验证-滚动前向.csv) | 样本多次使用，前向窗口与研究区间有重叠 |
| 七项复核 | [规则与结果](seven/README.md) · [策略汇总](seven/策略汇总.csv) · [多空分户](seven/单向账户.csv) | 分开报告组合账户和单向账户 |
| 影子程序 | [本地与云端说明](shadow/README.md) · [云端源码](cloud/worker.mjs) | 2R、3R 分别只多和只空，四本独立模拟账本 |

GitHub 展示 HTML 源码。下载并解压报告包后，双击其中的 index.html 可查看四份独立报告。完整复算包包含相同报告、脚本、输入、逐笔账本和校验清单。仓库目录只保留适合浏览的文件，大型 JSON 输入及嵌套行情压缩包放在完整复算包中。

## 离线验证

解压完整复算包，在含有 check_all.py 的目录打开终端。已用 Windows、Python 3.11 和 Node.js 24 复核。保留 Python 断言。只核对文件可以加 `--hash-only`。

~~~powershell
python -B -X utf8 check_all.py
~~~

脚本先校验 SHA-256，再复核新旧版、两笔止损、两轮核心报告、50 U 月度表、七项研究和多空方向，最后运行本地与云端的离线测试。重新生成的临时表格会与归档比对。该步骤不需要登录、网络、历史库或交易账户。费用压力、净收益和止损等均按各阶段自己的模型计算。离线核验不会完整重放每一根分钟线，也不能证明策略有稳定收益。

## 深入复算

1. 另取 [12 月 27 日晚间累计历史库](https://github.com/eetdfy6-collab/Tide50-Quant-Lab/releases/download/research-20261227-range/Tide50-Combined-20261227.zip)，把解压后的 combined 文件夹与 review、seven 等放在同一层。在可写副本中重跑，以免覆盖归档结果。旧版行情和其他复算脚本见[前一版本](https://github.com/eetdfy6-collab/Tide50-Quant-Lab/releases/tag/research-20261227-range)。
2. 第一、二轮分别查阅 [02-core](02-core/复算说明.md) 和 [03-core](03-core/复算说明.md)。新旧版对照用到的原始程序位于[上轮公开源码](https://github.com/eetdfy6-collab/Tide50-Quant-Lab/tree/research-20261227-range/2026-12-27/02-cloud)，快速核验所需的四张旧表已包含在 comparison/ref 下。
3. fifty 与 double50 分别保存独立月份和七版试验。monthly2 保存中间版本的两个差异文件，共用文件见 review。nov 和 seven/fresh 提供公开行情获取脚本。历史行情预热输入已整理在包内。
4. [50 U 复核说明](review/复核与运行说明.md) 和 [七项复核说明](seven/README.md) 给出进一步操作。分钟引擎会消耗较多内存和时间。涉及外部接口的脚本只在主动获取公开行情时运行。

完整聊天、私有访问入口、鉴权材料、部署配置和在线运行数据库不随研究归档发布。
