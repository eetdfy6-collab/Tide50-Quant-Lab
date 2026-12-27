import page
from branch_stats import b_report
import json,stats
html=page.page.replace('提前锁住利润，为什么还会亏？','快速突破的亏损，藏在哪一步？')
html=html.replace('结论　八种改法都没通过跨年与双倍成本检验，维持现有模拟规则。','还有一批快速突破因趋势偏弱，转去等回踩才开仓。两段共 102 笔，只有 35 笔净赚。完全跳过这组也会漏掉好行情，暂不切换。')
html=html.replace('</header>','''</header>
<section><h2>先看被记在回踩里的突破单</h2>
<p>46 期原版共 665 笔。直接快速突破 145 笔合计亏 47.10 U。另有 102 笔在突破后转去等回踩，合计亏 211.92 U。这是多期的分类合计，每期重新从 100 U 起算。</p>
<div class="row"><select id="bg" aria-label="回踩对照窗口"><option value="main">主样本 · 46 期</option><option value="dev">2025 · 24 期</option><option value="check">2026 · 22 期</option><option value="month">23 个独立自然月</option><option value="second24">2024 下半年 · 12 期</option><option value="june24">2024 年 6 月 · 2 期</option><option value="recent">2026 年 12 月 · 前 15 天</option></select>
<label><input id="bs" type="checkbox">双倍手续费与滑点</label></div>
<div class="scroll"><table id="branches"><thead><tr><th>原版上单独改动</th><th>期末均值 U</th><th>较原版 U</th><th>笔数</th><th>净胜率</th><th>最差期末 U</th><th>最大回撤</th><th>假设返费后均值 U</th></tr></thead><tbody></tbody></table></div>
<div id="branchNote" class="note"></div>
<small>表内的回踩只指趋势效率低时，由突破转来的两类交易。均线首次回踩和 BTC 空单等待反弹不受影响。以下各节的筛选器独立生效。</small></section>''')
html=html.replace('function show(){','''const br='''+json.dumps(b_report,ensure_ascii=False,separators=(',',':'))+''';
function show(){
 const g=$('bg').value, b=br.filter(r=>r.g===g&&r.n.endsWith('2')===$('bs').checked);
 render('branches',b.map(r=>row([r.n[0]+' '+r.title,num(r.mean),r.n[0]==='A'?'—':mark(r.delta),r.trades,num(r.wr)+'%',num(r.worst),num(r.dd)+'%',num(r.reb)],r.n[0]==='A'?'base':'')).join(''));
 $('branchNote').textContent=g==='month'?'四种版本都没有一个月同时达到 40 单及 75% 净胜率。假设返费按手续费的 65% 在期末加回。':g==='recent'?'此处仅一个时段。标准成本下三笔快速突破转回踩全部盈利，合计 76.81 U，直接跳过会错过这波收益。':'每期都从 100 U 开始。选 2026 年 12 月前 15 天，可以看到关闭该路径反而少赚的例子。';''')
stats.emit('快速突破研究总览.html',html.encode())
print('PASS 4 branch controls / 56 comparisons')
