from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from shutil import copy2
import csv
p=Path.cwd()
out=(Path(__file__).resolve().parent / '../../../../../../../../../2026-12-23/new-chat/outputs').resolve()
out.mkdir(parents=True,exist_ok=True)
files=['100U首月风险复核.html','逐日起跑30天.csv','分期与连续回放.csv','逐笔交易.csv']
for filename,count in zip(files[1:],[3528,294,24537]):
 with open(filename,encoding='utf-8-sig') as z:assert len(list(csv.reader(z)))==count+1
for f in files:copy2(f,out/f)
inputs=['tape/'+t+'.json' for t in ['BTC','ETH','BNB','SOL','XRP']]+[str(f) for f in Path('inputs').glob('*.json')]+['spec/okx_public.json']
code=['rules.mjs','unified.mjs','sizing.mjs','audit.py','report.py']
docs=['方案.md','补充风险对照.md','tape/成交行情核验.md','spec/历史资金费率来源.md']
readme="""# 100 U 首月生存与执行风险研究
先用浏览器打开 100U首月风险复核.html。逐日起跑30天.csv 按配置代号 standard 和策略 FXG 筛选得到原研究方案的 84 个观察窗口。逐笔交易.csv 还应筛选全程连续，以免重复计算重叠的分段。
## 离线复算
在压缩包解压目录依次运行以下命令，使用支持 ES 模块及 Array.findLast 的 Node.js 和 Python 3.10 或更新版本。全程仅读写本地文件，脚本生成 unified.json、sizing.json 与报告，复算时覆盖解压目录内的同名结果。
```
node unified.mjs
node sizing.mjs
python -B report.py
```
report.py 会先执行 audit.py 的检查。unified.mjs 为主实验。sizing.mjs 为查看主结果后才加入的两个仓位探索对照。rules.mjs 是用于复算的本地信号函数副本，旧版本标志不表示云端已切换。
## 数据
inputs/sep-币名.json 与 main-币名.json 分别从 2026 年 8 月 31 日 16:00 和 10 月 1 日 00:00 开始，均为北京时间。m 为按一分钟递增的开高低收标记价，v 为按五分钟递增的合约张数，f 为资金结算时间戳和实际费率。sep 内有 9 月起点前 100 根已完成小时标记价 warm，以及与 m 对齐的成交分钟开高低收及成交张数 deals。tape 下的五币 JSON 为 10 月至 12 月的成交分钟线，时间戳在首列。时间戳是 UTC 毫秒。spec 是合约快照，inputs 还包含公开档位。包内包含离线计算所需的清洗后数据，行情核验说明中提到的上游归档与抓取脚本留在原研究目录，可离线复算，无须重新抓取。
## 解释
所有滚动与分期回放都是分别从 100 U 出发。CSV 中的时间使用北京时间，分钟内触线的记录以该分钟末尾表示，无法确定真实成交秒数。同一时段反复用于不同的风险假设，不能把各行损益相加。冲击值为理论扣减，负值只能理解为损失超过权益，未模拟真实交易所的强平处理。首次空仓低于标准预算时间是低于 5 U 加目标名义乘单边费滑时的预警数，不等于不能交易。缩仓方案亦沿用这一参照。未连接私人账户。
"""
archive=out/'100U首月风险复核与复算包.zip'
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=4) as z:
 for f in files+inputs+code+docs:z.write(f)
 z.writestr('先读我.md',readme)
with ZipFile(archive) as z:
 assert z.testzip() is None
 print('ZIP OK',len(z.namelist()))
print([(x.name,x.stat().st_size) for x in out.iterdir()])