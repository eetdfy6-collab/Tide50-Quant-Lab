from common import *
def tab(n):return rd('reports/'+n+'.csv')
plan=json.loads(Path('out/decision.json').read_bytes())
assert plan['chosen']=='EBR'
assert [x['keep'] for x in plan['plan']]==['C','E','EB','EBR']
names={'C':'双币切换基准','S':'连续两根失效退出','V':'单独收紧保护','E':'只筛选 ETH 空单','EX':'完全去掉 ETH 空单','SE':'失效与 ETH 筛选','B':'只改 BTC 反弹确认','EB':'两道空单确认','BX':'BTC 空单双币向下','SEB':'前三项均开启','R':'单独动态止盈','EBR':'两道确认加动态止盈','RP':'仅双币顺势跟踪','SEBR':'四项全部开启'}
assert set(plan['variants'])==set(names)
p={'names':names,'stats':{},'gate':[z for z in tab('月度门槛') if z['情景']=='基准'],'risk':[z for z in tab('首月风险') if z['范围']=='逐日'],'passed':tab('顺序自查'),'top':[z for z in tab('低于本金和利润集中') if z['区间']=='完整连续'],'steps':plan['plan'],'trail':[z for z in tab('移动止盈核对') if z['区间']=='新增两月' and z['方案']=='EBR'],'ninety':[z for z in tab('90天独立复算') if z['情景']=='base'],'month':[z for z in tab('逐月连续') if z['区间']=='完整连续' and z['方案'] in ('C','EB','EBR')],'stops':[z for z in tab('提前止损对照') if z['区间']=='已知段']}
assert len(p['stops'])==20 and len(p['trail'])==7 and len(p['ninety'])==24
assert all(float(i['差额'])<0 for i in p['trail'])
assert not any(int(v['同时达标']) for v in p['gate'])
for g in ('dev','new','all'):
 daily=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for r in rd('out/'+g+'-stats.csv'):
  if r['period']!='all':continue
  k=r['key'];val=100;curve=[100]
  for date,u in sorted(daily[k].items()):val+=u;curve.append(round(val,4))
  assert abs(float(r['end'])-val)<.00001
  a={f:(float(r[f]) if r[f] else None) for f in 'count w wr end net low dd held avg gross fee slip fund reb60 reb65 winAvg lossAvg largestLoss streak same tp minTP ethN eth btcN btc fails armed locks under below'.split()}
  a.update(id=r['n'],curve=curve,start=r['from'],stop=r['to']);p['stats'][k]=a
assert len(p['stats'])==252
p['joined']=tab('连续账户风险')
p['overlap']=[x for x in tab('同向重叠') if x['方案']=='EB']
p['entries']=[x for x in tab('连续开仓月份') if x['方案'] in ('EB','C','EBR')]
assert len(p['overlap'])==12 and len(p['entries'])==72 and not any(int(x['同时达标']) for x in p['joined'])
css,js=Path('archive/layout.txt').read_text('utf8').split('<script>')
js=js.split('</script>')[0].replace("a.id==='L'","a.id==='C'").replace("　L ","　C ")
html=Path('template.html').read_text('utf8').replace('@CSS@',css).replace('@DRAW@',js).replace('@DATA@',json.dumps(p,ensure_ascii=False,allow_nan=False,separators=(',',':')))
put('reports/四项P0研究.html',html)
print('PASS report',len(html.encode()),sha(html.encode()))
