from stats import *
import zipfile
out=Path('../report')
a=sorted(au,key=lambda x:x['t'])
csvout('01-逐笔复盘','编号 币种 方向 开仓 平仓 入场价 离场价 初始止损重算 初始止盈重算 开仓名义 毛额 手续费 滑点 资金费 净额 原因 评级 距边ATR 同向已有 量比 主动差比例 持仓量变化百分数 溢价bp 信号后顺向偏移bp 前日高 前日低 小时位置 边界 信号收盘 初始止损比例 有利百分数 不利百分数 退出后60分顺向百分数 重触入场 重触目标 结构失效 是否不合步长 上次费率'.split(),[[x['id'],x['sym'],'多' if x['dir']==1 else '空',stamp(x['t']),stamp(x['xt']),*[x[k] for k in 'entry exit stop take amount gross fees slip fund net why quality dist held vr delta oi premium shift pdH pdL level edge close sl'.split()],x['path']['fav'],x['path']['adv'],x['next']['end'] if x['next'] else None,x['crossed'],x['crossedTP'],stamp(x['failure']) if x['failure'] else None,x['stepError'],x['fund']] for x in a])
rows=[]
for k,ac in d['accounts'].items():
 for r in ac['ledger']:
  id=next(t['id'] for t in a if t['k']==k and t['sym']+'USDT'==r[1] and r[0] in [t['t'],t['xt']])
  rows.append([id,stamp(r[0]),*r,*([None]*(12-len(r)))])
csvout('02-原始成交','编号 北京时间 毫秒 合约 动作 有向数量 成交价 手续费 资金费 平仓净额 原因 开仓名义 保证金 杠杆'.split(),sorted(rows,key=lambda r:r[2]))
csvout('03-分段检验','窗口 策略 变化 成本倍数 平仓 胜率百分数 平均净 总净 最大回撤百分数 在仓时间百分数 平均仓数 价格毛额 手续费 滑点 资金费'.split(),[[r['seg'],title[r['key']],variants[r['variant']],r['cost'],r['n'],100*r['w']/r['n'] if r['n'] else None,r['pnl']/r['n'] if r['n'] else None,*[r[i] for i in 'pnl dd exposure meanlegs gross fees slip funding'.split()]] for r in R])
for name,obj in [('04-历史模拟成交',T),('05-等时事件',G),('06-旧引擎回放',get('legacy'))]:
 fields=list(obj[0])
 csvout(name,fields,[[x[k] for k in fields] for x in obj])
csvout('07-五分钟权益','分段 策略 方案 毫秒 权益'.split(),get('equity'))
for file in out.glob('*.csv'):
 with file.open(encoding='utf-8-sig') as f:
  r=csv.reader(f);header=next(r);sizes=collections.Counter(len(row) for row in r)
  print(file.name,sizes);assert list(sizes)==[len(header)]
(out/'复算说明.txt').write_text("""所有表格使用 2026 年北京时间，毫秒为 Unix 纪元毫秒。空白表示未记录或无法验证。S 为短线，B 为波段。1/2/3/4 对应报告第 11 页的四段。old 是旧假突破，edge 是现顺势，base 是 15 分钟确认。ref 原版，wait 等确认，vol 放量，rate 避净付方，cap 同向限二，near 一倍 ATR 内，invalid 结构退出，wide 放宽止损，target 放远止盈，delta 主动量，oi 持仓量。before-150 和 before-continuous 是两份早期代码，末尾 1 或 2 指成本倍数。方向 1 为多，-1 为空。
04 中 t、xt、origin 为开仓、平仓、信号，atr 单位 %，ext 是前日突破，oi、delta、rate 为小数比例。post 为离场后下一完整 60 分钟有向变动百分数，again 重新触及成交入场价。05 为重叠信号事件，t 为原信号，now、later 均为固定 60 分钟净收益 U，drift 为位移 bp。07 是每五分钟抽取，实际回撤按分钟计算。
离线复算使用 Node 24 与 Python 3.11，进入 study 运行 python -B build.py，再运行 node audit.mjs、node replay.mjs、node legacy.mjs。统计脚本 python -B stats.py 需要 numpy。无需登录或联网。行情按公开数据冻结。bulk 是分钟和其他历史序列，data 包含资金费及合约规格。m 标记1分钟，s 标记5分钟，h 标记小时，i 指数5分钟，v 成交5分钟，oi 和 flow 为5分钟持仓及主动成交，后缀 h 为小时。按行首毫秒排序使用。为避免误操作，不含部署配置与管理工具。不要公开自己的模拟交易明细。
""",encoding='utf-8-sig')
files=[*out.glob('*.csv'),out/'复算说明.txt',*Path('bulk').glob('*.json'),*Path('data').glob('*-f-0.json'),*Path('data').glob('*-r-0.json'),*Path('src').glob('*.mjs')]+list(map(Path,['plan.md','build.py','audit.mjs','replay.mjs','common.mjs','legacy.mjs','stats.py','snapshot.json','latest.json','audit.json','results.json','legacy.json','events.json','replays.json']))
manifest={('study/'+str(f).replace(chr(92),'/') if f.parent!=out else f.name):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
with zipfile.ZipFile(out/'复盘与回测数据.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f,name in zip(files,manifest):z.write(f,name)
 z.writestr('sha256.json',json.dumps(manifest,indent=1,ensure_ascii=False))
with zipfile.ZipFile(out/'复盘与回测数据.zip') as z:
 assert not z.testzip()
 assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in manifest.items())
print('hash verified',len(files))
