# 量价与逐笔成交研究 · 复算指南
本轮目录是 flow。解压到英文短目录，在包含 flow 和 waves 的根目录运行。使用 Python 3.11.9、NumPy 2.4.6、Node.js v24.22.2 实测。用 python --version、python -c "import numpy;print(numpy.__version__)"、node --version 复核本机版本。不要使用优化模式，Python 必须启用断言。
## 默认复核
~~~powershell
python -B -X utf8 flow/check.py
~~~
只读本地缓存。核对七份 SHA256 清单，复核新增行情和逐笔成交，重跑 23 个自然月、独立留出的 4 个窗口以及逐笔分组。Python 从历史分钟线重新提取全部区间候选，独立对账含浮动权益和最大回撤，重建 CSV、HTML 后比对字节。带 --all 再重跑其他旧窗口的 Node 账户。
## 分步重建
原研究程序及行情不变，flow 内附派生源与统一差异。waves/SHA256SUMS 保存原件散列，flow/SHA256SUMS 保存新文件散列。旧研究 ZIP 的 SHA256 为 fee4873af0126da1425fe4a4a8f4140290f550a611b11126a48017a41086e7f0。原件复核可用 Get-FileHash -LiteralPath waves/study.mjs,waves/ageBase.mjs,waves/ageDouble.mjs,waves/input.mjs 进行。生成脚本只写 flow 的派生文件。复核命令不修改原件。
~~~powershell
python -B -X utf8 flow/exit_build.py --write
python -B -X utf8 flow/reconcile.py --write
python -B -X utf8 flow/march/verified.py --verify
python -B -X utf8 flow/resolve.py --verify
foreach ($k in 'month','early','janfeb','march24','april24','may24','june24','july','august','sept','outside','hold','hold23','holdOct','holdNew','holdMay') {
  node --max-old-space-size=5600 flow/sim.mjs all "--$k" --save
  node --max-old-space-size=5600 flow/exit.mjs all "--$k" --save
}
python -B -X utf8 flow/book.py
node --max-old-space-size=5600 flow/sim.mjs all --month --micro --save
python -B -X utf8 flow/audit.py
python -B -X utf8 flow/report.py
~~~
逐笔数据只保留信号前已收盘的五分钟原始 CSV 行，按压缩包原始 SHA256 和片段摘要留痕。复取时在单独副本中使用 flow/days.py，先读缓存，缺文件才访问公开日包。超大文件参考 flow/retry.py。接口由 flow/tape.py 的 index 函数查询，按不超过一周的范围核对文件链接，实际来源见逐笔来源.csv。五分钟与一分钟成交线的交叉核对中，2023 年 3 月 17 日有两段零成交开头的差异。flow/resolve.py 比对原始逐笔与各有成交分钟和整段 OHLC、张数。原始分钟线不作改写。
## 回退
仅增加 flow 及桌面研究副本。运行时没有更改线上系统或旧实验。若需移出本轮研究，在未改名的工作目录且目标名未占用时可执行以下可逆重命名，保留原文件。
~~~powershell
Rename-Item -LiteralPath .\flow -NewName 'flow-已归档'
~~~
恢复时运行 Rename-Item -LiteralPath .\flow-已归档 -NewName 'flow'。桌面副本独立，不影响程序。
