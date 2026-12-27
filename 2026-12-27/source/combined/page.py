from pathlib import Path
import csv,json,sys
def rows(file):return list(csv.DictReader(open('results/'+file+'.csv',encoding='utf-8-sig')))
data=[rows(n) for n in ('整户对照','确认去留','分支盈亏','逐期权益')]
html="""<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>潮汐 · 确认的代价</title>
<style>
*{box-sizing:border-box}body{background:#f5f4ef;color:#122d36;max-width:1080px;margin:auto;padding:18px;font:15px/1.55 "Microsoft Yahei",sans-serif}header{padding:24px;background:#123e44;color:white;border-radius:14px}h1{font-size:clamp(23px,4vw,34px);margin:6px 0}small{opacity:.8}h2{font-size:18px;margin:22px 0 8px}select{background:white;padding:8px;border-radius:6px;border:1px solid #ccd6d4;margin:5px 4px 5px 0;font:inherit;max-width:100%}nav{margin:12px 0}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(138px,1fr));gap:8px}article div,section{padding:12px;background:white;border-radius:10px;border:1px solid #dde2df}b{display:block;font-size:22px}section{padding:0;overflow:auto;max-height:465px}table{width:100%;font-size:14px;text-align:right;white-space:nowrap;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:9px 10px;border-bottom:1px solid #edf0ee}th{background:#d9e8e3}tr.sel, tr.sel td:first-child{background:#c9eee0}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#eaf0ec}.up{color:#087053}.dn{color:#b64135}p{margin:8px 0} @media(max-width:480px){body{padding:9px}header{padding:14px}td,th{padding:8px}}
</style><header><small>潮汐 · 离线研究　 BTC / ETH　 100 U　 100 倍</small><h1>多等一次确认，值不值？</h1>主样本中，快速回踩放宽条件后亏得更多。普通回踩增加确认后减亏，但整户仍低于本金。</header>
<nav><select id=g aria-label=样本><option value=main>主样本 · 46 期</option><option value=y25>2025 · 24 期</option><option value=y26>2026 · 前 22 期</option><option value=prior>2024 年 3–12 月</option><option value=new>新增 · 2024 年 1–2 月</option><option value=dec>2026 年 12 月两段</option><option value=month>23 个自然月</option></select><select id=c aria-label=成本><option value="">标准成本</option><option value=2>双倍成本</option></select><select id=n aria-label=策略></select></nav>
<article id=metrics></article><small>每期从 100 U 重启。差额均相对 Y，已扣手续费、滑点和资金费，返佣另算。月份和半月样本重叠。</small>
<h2>整户对照</h2><section id=compare></section>
<h2>原版快速回踩单被 Y 拦在哪一步？</h2><p>按原版已成交信号分组。被拦的单在 Y 中没有成交，原单盈亏仅供诊断。</p><section id=reasons></section>
<h2>选定方案各类订单的净贡献</h2><section id=parts></section>
<h2>逐期账户 · 按余额从低到高</h2><section id=periods></section>
<p><small>A 回踩后直接执行，F 跳过快速回踩，Y 等五分钟线再次确认。C 同时要求强度与缩量才提前，X 和 V 分开检验，N 把确认门槛放宽至中点，G 提高直接突破门槛。K 与 O 是事后追加对照。2026 年 12 月两段分别为 15 天和 10 天。交易间未按实盘排队或精确强平引擎模拟。</small></p>
<script>
const [s,w,b,a]=DATASET,el=k=>document.getElementById(k),num=x=>(+x).toFixed(2),money=x=>'<span class="'+(x<0?'dn':'up')+'">'+(x>0?'+':'')+num(x)+'</span>';
el('n').innerHTML=s.slice(0,10).map(i=>'<option value="'+i.n+'">'+i.n+' · '+i.name+'</option>').join('');el('n').value='O';
function table(id,head,z){el(id).innerHTML='<table><thead><tr>'+head.split(' ').map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+z.map(([v,...q])=>'<tr class="'+(v?'sel':'')+'">'+q.map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function draw(){let g=el('g').value,c=el('c').value,n=el('n').value+c,u=s.filter(i=>i.group===g&&i.n.slice(1)===c),r=u.find(i=>i.n===n),sub={main:['dev','check'],y25:['dev'],y26:['check'],prior:'march24 april24 may24 june24 july august sept outside hold'.split(' '),new:['janfeb'],dec:['recent','last'],month:['month']}[g];
el('metrics').innerHTML=[['平均期末 U',num(r.eq)],['比 Y 多留 U',money(r.delta)],['最差期末 U',num(r.worst)],['盈利期数',r.profitable+' / '+r.periods]].map(([l,v])=>'<div>'+l+'<b>'+v+'</b></div>').join('');
table('compare','方案 平均期末 比Y多留 笔数 净胜率 最大回撤 最差期末 假设返65%后均值',u.map(i=>[i.n===n,i.n[0]+' '+i.name,num(i.eq),money(i.delta),i.trades,num(i.winPct)+'%',num(i.maxDD)+'%',num(i.worst),num(i.rebEq)]));
table('reasons','最终判定 原笔数 原赢家 原净额 Y成交净额',w.filter(i=>i.group===g&&i.cost===(c||'1')).map(i=>[false,({fill:'确认并入场',lost:'失守',expired:'到期',drift:'复核未过',conflict:'信号冲突',noOffer:'无对应记录'})[i.reason]||i.reason,i.count,i.wins,money(i.before),i.reason==='fill'?money(i.after):'—']));
table('parts','路径 成交 盈利 毛额 手续费 滑点 资金收付 净额 比Y多留',b.filter(i=>i.group===g&&i.n===n).map(i=>[false,({quick:'快速回踩',retest:'普通回踩',fast:'快速直接',breakout:'通道突破',wait:'BTC反弹空',pullback:'均线回踩'})[i.type],i.count,i.wins,money(i.gross),num(i.fee),num(i.slip),money(i.fund),money(i.net),money(i.change)]));
table('periods','开始日 期末 比Y多留 成交 盈利 回撤 最低权益',a.filter(i=>sub.includes(i.g)&&i.n===n).sort((x,y)=>x.eq-y.eq).map(i=>[false,i.start.slice(0,10),num(i.eq),money(i.delta),i.count,i.win,num(i.dd)+'%',num(i.low)]))}
document.addEventListener('change',draw);draw()</script></html>"""
p=Path('results/确认代价.html');raw=html.replace('DATASET',json.dumps(data,ensure_ascii=False,separators=(',',':'))).encode()
if '--check' not in sys.argv:p.write_bytes(raw)
assert p.read_bytes()==raw
print('PASS dashboard',len(raw))
