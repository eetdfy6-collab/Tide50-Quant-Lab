from common import *
def data(n):return rd('reports/'+n+'.csv')
groups=['joined','full','oos']
p={'names':{z['编号']:z['方案'] for z in data('方案总览')},'stats':{}}
for g in groups:
 daily=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for z in rd('out/'+g+'-stats.csv'):
  if z['period']!='all':continue
  k=z['key'];v=100;seq=[v]
  for day,r in sorted(daily[k].items()):v+=r;seq.append(round(v,4))
  assert abs(v-float(z['cash']))<.00001
  a={f:float(z[f]) if z[f]!='' else None for f in 'trades w wr net cash dd low avg gross fees slip fund reb60 reb65 held streak same tp minTP requests maker bN bNet zN zNet outOfTape'.split()}
  a.update(start=z['start'],stop=z['end'],id=z['n'],curve=seq)
  p['stats'][k]=a
p.update(risk=data('回本与利润集中'),months=[v for v in data('账户逐月') if v['区间']=='全期连续'],win=[z for z in data('30天风险') if z['范围']=='全期'],paired=[z for z in data('同日开跑比较') if z['范围']=='固定不重叠' and z['成本']=='基准'],gates=[z for z in data('完整月达标') if z['条件']=='基准'],parts=[z for z in data('开仓分解') if z['分类']=='币种方向' and z['编号'] in ['W','PW','T','C'] and z['区间']=='全期连续'],dif=[r for r in data('变化拆解') if r['区间']=='全期连续'],trades=[v for v in data('逐笔复盘') if v['区间']=='新增两月' and v['编号'] in ['T','C']])
assert len(p['stats'])==216 and len(p['names'])==len(p['gates'])==12 and len(p['win'])==18
p['cut']=rd('out/fullmonths.csv')
assert len(p['cut'])==18
table('剔除未完十二月','方案 情景 截止 开单 净胜 期末 最大回撤百分比 最低权益 BTC空单 BTC空净利',[[r['model'],r['cost'],r['stop'],r['n'],r['w'],r['end'],r['dd'],r['low'],r['btcN'],r['btcPnl']] for r in p['cut']])
layout=Path('layout.txt').read_text('utf8')
css,js=layout.split('<script>')
js=js.split('</script>')[0].replace("a.id==='L'","a.id==='W'").replace("　L ","　W ")
page=Path('template.html').read_text('utf8').replace('@CSS@',css).replace('@DRAW@',js).replace('@DATA@',json.dumps(p,ensure_ascii=False,allow_nan=False,separators=(',',':')))
put('reports/行情切换研究.html',page)
print('PASS HTML',len(page.encode()),sha(page.encode()))
