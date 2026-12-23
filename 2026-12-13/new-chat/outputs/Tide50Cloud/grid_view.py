"""Read the separate BTC grid ledger; this script has no order or launch command."""
import csv,io,json,math,sys
import manage as m

REPORT=m.ROOT/'cloud-report-grid'
RUN='tide-grid-btc-200-20261220-v1'
def output(r):
    g=r.get('state')
    m.check(g and g['version']==RUN and g['mode']=='paper' and g['venue']=='OKX' and g['end']==1798489789485 and g['cost']==1,'网格尚未启动或账本不匹配')
    pol=g['policy']
    expected=dict(capital=200,first=.5,leverage=30,margin='cross',maxAdds=20,multiplier=1.01,direction='auto-one-way',symbol='BTC-USDT-SWAP',step=.002,tp=.008,sl=.046,addTrigger='grid-recross')
    m.check(all(pol.get(k)==v for k,v in expected.items()),'网格参数不符')
    REPORT.mkdir(exist_ok=True)
    ledger=g['ledger']
    pnl=0;closed=wins=0;qty=total=paid=fees=0;depth=0
    detail=io.StringIO(newline='')
    wr=csv.writer(detail,lineterminator='\n')
    wr.writerow('北京时间 轮次 操作 层数 标记价 成交价 有向持仓变动BTC 初始保证金U 开仓名义额U 手续费U 整轮资金费U 整轮净额U 原因'.split())
    for z in ledger:
        q=z['qty']
        m.check(z['group']==closed+1 and g['start']<=z['t']<=g.get('finished',g['last']),'时间或轮次异常')
        if z['net'] is None:
            m.check(depth<20+1 and z['layer']==depth+1 and q*qty>=0 and abs(z['margin']-.5*1.01**depth)<1e-8,'网格补仓异常')
            m.check(abs(abs(q)*z['price']-30*z['margin'])<1e-8,'名义金额异常')
            qty+=q;total+=z['notional'];depth+=1;paid+=z['fee']
        else:
            m.check(depth and depth==z['layer'] and abs(qty-q)<1e-8,'网格平仓异常')
            m.check(abs(qty*z['price']-math.copysign(total,qty)-paid-z['fee']+z['funding']-z['net'])<1e-7,'平仓净额不符')
            pnl+=z['net'];closed+=1;wins+=int(z['net']>0)
            qty=total=paid=depth=0
        fees+=z['fee']
        wr.writerow([m.cn(z['t']),z['group'],z['action'],z['layer'],z['mark'],z['price'],q if z['net'] is None else -q,z['margin'],z['notional'],z['fee'],z.get('funding',''),z['net'],z['reason']])
    p=g['position'] or {}
    floating=qty*(g['price']-p.get('avg',0))
    m.check(depth==p.get('layers',0) and abs(qty-p.get('qty',0))<1e-9 and closed==g['closed'] and wins==g['wins'],'持仓或轮数异常')
    m.check(abs(g['eq']-200-pnl+paid-p.get('funding',0)-floating)<1e-7 and abs(fees-g['fees'])<1e-7,'权益或手续费异常')
    m.check(abs(sum(x['delta'] for x in g['settlements'])-g['funding'])<1e-7,'资金费不符')
    m.save(REPORT/'snapshot.json',json.dumps(g,ensure_ascii=False,allow_nan=False))
    m.save(REPORT/'trades.csv','\ufeff'+detail.getvalue())
    side='空仓' if not p else '多单' if p['side']>0 else '空单'
    rows=['# BTC 永续 · 马丁网格模拟','',f"北京时间 {m.cn(g['start'])} 开始，行情截至 {m.cn(g['last'])}。"+('已结算' if g['complete'] else '预计于 '+m.cn(g['end'])+' 结束。'),
          f"单独本金 200 U，权益 {g['eq']:.4f} U，净盈亏 {g['eq']-200:+.4f} U，收益率 {g['eq']/200-1:+.3%}，最大回撤 {g['dd']:.2%}。",'',
          f"BTC 标记价 {g['price']:.2f}，{side}，已补 {max(0,depth-1)}/20 次，浮动盈亏 {floating:+.4f} U。{g['status']}。"]
    if g.get('update23'):
        rows+=['',f"小时收盘方向筛选生效于 {m.cn(g['update23']['since'])}，以来净盈亏 {g['eq']-g['update23']['eq']:+.4f} U。"]
    if p:
        nxt='已满层' if p['next'] is None else f"{p['next']:.2f}"
        rows.extend(['',f"持仓均价 {p['avg']:.2f}，下一格 {nxt}，整轮止盈 {p['take']:.2f}，整轮止损 {p['stop']:.2f}。已用初始保证金 {p['margin']:.4f} U，开仓名义 {total:.4f} U。"])
    win=f'{wins/closed:.1%}' if closed else '暂无样本'
    rows+=['',f"已平 {closed} 轮，胜率 {win}，累计手续费 {fees:.5f} U，估算资金费 {g['funding']:+.5f} U。",f"已采样 {g['count']} 次，估计缺测 {g['missed']/60000:.2f} 分钟。{g.get('message') or ''}",'','仅模拟。标记价每分钟采样，资金费按结算前一根小时线收盘估算。未模拟强平和合约步长。','', '[成交记录](trades.csv) · [参数与历史对照](../BTC马丁网格.md)']
    m.save(REPORT/'状态.md','\n'.join(rows)+'\n')
    if g['complete']:m.save(REPORT/'final.md','\n'.join(rows)+'\n')
    print(m.cn(g['last']),g['status'],g['eq'],side,'补仓次数',max(0,depth-1),'平仓轮数',closed,'采样',g['count'],'告警',g.get('message') or '无','下次调度',m.cn(r['next']) if r.get('next') else '无')
    return g
if __name__=='__main__':
    output(m.call('grid/snapshot'))
