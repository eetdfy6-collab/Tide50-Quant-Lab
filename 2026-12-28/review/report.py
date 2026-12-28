from audit import names
from diag import *
def read(f):
 with (p/(f+'.csv')).open(encoding='utf-8-sig') as h:
  return [{k:(v if k in ['month','bestmonth','worstmonth','title','strategy','code']else float(v))for k,v in r.items()}for r in csv.DictReader(h)]
stat=read('stats');monthly=read('accounts')
def pick(k,cost=1):return next(a for a in stat if a['code']==k and a['cost']==cost)
def month(k,cost,mo):return next(r for r in monthly if r['code']==k and r['cost']==cost and r['month']==mo)
def num(v):return '—' if v is None else f'{v:,.2f}'
def pct(x):return num(x)+'%'
def table(head,rows):
 return '<div class="scroll" tabindex="0"><table><thead><tr>'+''.join('<th>'+k+'</th>'for k in head.split())+'</tr></thead><tbody>'+''.join(('<tr class="hi">' if 'LGguard'in str(a[0])else '<tr>')+''.join('<td>'+str(i)+'</td>'for i in a)+'</tr>'for a in rows)+'</tbody></table></div>'
def small(keys):
 out=[]
 for s in keys:
  a=pick(s);out.append([names[s],num(a['permonth']),pct(a['wr']),num(a['mean']),num(a['median']),num(a['best']),num(a['worst']),int(a['loss']),num(pick(s,2)['mean'])])
 return table('规则 月均笔数 净胜率 月均净额U 中位数U 最好余额U 最差余额U 亏损月数 双倍月均净额U',out)
def breakdown(keys):
 out=[]
 for s in keys:
  a=pick(s);out.append([names[s],int(a['own']),num(a['ownnet']),int(a['miss']),num(a['missnet']),num(a['inc']),int(a['better']),int(a['worse'])])
 return table('新增信号 专属成交笔数 专属净额U 少做原单笔数 少做原单净额U 全户差额U 多赚月份 少赚月份',out)
def extra():
 def source(k):
  with (p/('验证-'+k+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
 a=source('成本敏感性');w=source('滚动前向')
 def fetch(g,k,c):return next(q for q in a if q['区间']==g and q['止盈距离倍数']==str(k) and q['成本档']==str(c))
 def cell(r,key):return num(float(r[key]))
 def gets(g,k,c):return cell(fetch(g,k,c),'月均净额U')
 def fine(g,k):return [str(k)+' 倍']+[gets(g,k,c)for c in [1,2,3]]+[cell(fetch(g,k,3),'最差月末U'),cell(fetch(g,k,3),'最大月内回撤%')+'%']
 risk=table('止盈距离 标准月均U 双倍压力月均U 三倍压力月均U 三倍最差月末U 三倍最大回撤',[fine('研究',k)for k in [2,2.5,3,3.5,4]])
 walk=table('成本 成交数 净胜率 月均净额U 中位数U 亏损月数 最差月末U 最大月内回撤 翻倍月数',[[desc,r['成交数'],cell(r,'净胜率%')+'%',cell(r,'月均净额U'),cell(r,'月中位数U'),r['亏损月数'],cell(r,'最差月末U'),cell(r,'最大月内回撤%')+'%',r['翻倍月数']]for n,desc in enumerate(['标准','双倍压力','三倍压力'],1)for r in [fetch('前向','滚动',n)]])
 ext=table('止盈距离 标准月末U 双倍压力月末U 三倍压力月末U 标准胜率 标准最大回撤',[[str(k)+' 倍']+[cell(fetch('补测',k,i),'最差月末U') for i in [1,2,3]]+[cell(fetch('补测',k,1),s)+'%'for s in ['净胜率%','最大月内回撤%']] for k in [2,3]])
 windows=table('训练首月 训练末月 检验月 止盈倍数 标准净额U 双倍压力净额U 三倍压力净额U',[[r[k]for k in ['训练首月','训练末月','检验月','选中止盈倍数']]+[cell(r,str(c)+'档检验净额U')for c in [1,2,3]]for r in w])
 return dict(sensitivity=risk,walk=walk,extraTest=ext,windows=windows)
def main():
 h=(p/'page.html').read_text(encoding='utf-8-sig')
 for k,v in dict(**extra(),style=(p/'style.css').read_text(encoding='utf-8-sig'),summary=json.dumps(stat,ensure_ascii=False,separators=(',',':')),month=json.dumps(monthly,ensure_ascii=False,separators=(',',':')),overview=small(['guard','impulse','high','volume','strong','touchvol','renew']),shorts=breakdown(['down','deep','regime','btclow','doublegate','quiet','confirm']),take=small(['guard','triple','quad','trail'])).items():h=h.replace('@@'+k+'@@',v)
 assert '@@'not in h
 (p/'50U月度翻倍研究-信号与退出.html').write_text(h,encoding='utf8')
 for f,cols,arr in [('分月','code 方案 月份 成本倍数 开仓笔数 净赢笔数 月末权益U 净盈亏U 月内最大回撤% 最低权益U 手续费U 估算滑点U 资金费净收支U 持仓分钟 双仓分钟 月末翻倍 三项目标均达到 新机制成交 新机制净额U 新机制净赢笔数 新增笔数 新增净额U 错过原单笔数 错过原单净额U 较原版净增U',monthly),('汇总','code 方案 成本倍数 样本月数 总笔数 净赢笔数 净胜率% 月均笔数 每笔净盈亏U 月均净盈亏U 月中位盈亏U 最好余额U 最好月 最差余额U 最差月 月内最大回撤% 最低权益U 盈利月数 亏损月数 持平月数 翻倍月数 至少40笔月数 三项目标均达到月数 月均价差毛额U 月均费滑U 前22月平均净额U 后23月平均净额U 新机制成交 新机制净赢笔数 新机制净额U 新增笔数 错过原单笔数 错过原单净额U 全户较原版净增U 多赚月数 少赚月数 去掉最优增量月后的净增U',stat)]:
  assert len(cols.split())==len(arr[0]),(len(cols.split()),len(arr[0]))
  save('50U月度翻倍研究-'+f,[dict(zip(cols.split(),[round(v,6)if isinstance(v,float)else v for v in z.values()]))for z in arr])
if __name__=='__main__':main()
