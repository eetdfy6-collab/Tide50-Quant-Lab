from public_feed import *
import sqlite3,statistics,math
def status():
 db=sqlite3.connect((P/'paper.db').as_uri()+'?mode=ro',uri=True,timeout=5)
 rows=db.execute('select count(*),min(t),max(t) from ticks').fetchone()
 count,start,last=rows
 if not count:print('还没有成功记录的分钟');return
 end,info=db.execute('select seen,details from ticks order by t desc limit 1').fetchone()
 q=json.loads(info);lag=(timestamp()-end)/1000;n=(last-start)//M+1
 print('OKX 公开行情影子实验   只读模式')
 print('开始',stamp(start),'   预计截止',q['stop'])
 print('最新有效写入',q['seen'],'   距现在 %.1f 秒'%lag)
 print('已记录 %d / %d 个分钟，缺 %d 个，已覆盖 %.2f%%'%(count,n,n-count,count*100/n))
 if lag>130:print('注意　超过两分钟没有新记录，请检查电脑休眠、进程与网络状态。')
 print('本轮允许新开模拟仓' if q['fresh'] else '本轮暂停新开模拟仓，正在预热、恢复或处于熔断状态')
 print('本次处理耗时',q['cycleMs'],'毫秒，距离分钟起点',q['delayMs'],'毫秒')
 for s,r in q['quotes'].items():print(s,'盘口请求',r['bookMs'],'毫秒，价差 %.3f 基点'%r['spreadBps'],'近 24 小时波幅 %.2f%%'%(100*q['indicators'][s]['amp']),q['indicators'][s]['regime'])
 names={'guardLong':'原版只多','guardShort':'原版只空','tripleLong':'三倍止盈只多','tripleShort':'三倍止盈只空'}
 for name,r in q['accounts'].items():
  print('%s　权益 %.3f U　开仓 %d　平仓 %d　已实现 %.3f U　最大回撤 %.2f%%　当前持仓 %s'%(names[name],r['eq'],r['entries'],r['closed'],r['net'],100*r['dd'],'、'.join(r['positions'])or '空仓'))
 print('共记录采样错误',db.execute('select count(*) from problems').fetchone()[0],'次')
 for t,reason in db.execute('select * from problems order by seen desc limit 3'):print(stamp(t),reason[:140])
 laglist=[];rejects=0;trange={};times=set()
 for (j,)in db.execute('select details from ticks'):
  v=json.loads(j);laglist.append(v['cycleMs']);rejects+=len(v['rejections'])
  for s,r in v['indicators'].items():
   trange.setdefault(s+' '+r['regime'],set()).add(v['at'][:10])
 print('观测日数按波动相对高低统计，同一日可同时出现两种状态')
 for k,t in sorted(trange.items()):print(k,len(t),'天')
 print('完整采样耗时中位 %.0f ms，95 分位 %.0f ms，本地模拟拒绝 %d 次'%(statistics.median(laglist),sorted(laglist)[math.ceil(.95*len(laglist))-1],rejects))
 orders=[json.loads(j)for j, in db.execute('select details from orders order by t')]
 sl=[o['bookBps']for o in orders if o['bookBps']is not None]
 print('盘口模拟成交均值 %.3f 基点'%statistics.mean(sl) if sl else '还没有可统计的盘口模拟成交滑点。')
 print('无交易所订单。真实成交滑点和交易所拒单率尚不可测。')
if __name__=='__main__':status()
