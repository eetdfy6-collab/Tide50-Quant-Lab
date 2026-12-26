from audit import *
def data(n):
 with Path('results',n+'.csv').open(encoding='utf-8-sig') as fp:return list(csv.reader(fp))[1:]
oi=rd('out/oi-only.csv');assert len(oi)==60
table('仅持仓量','周期 分组 滞后格数 规则 成本倍数 开始 结束 笔数 净胜 胜率百分比 净利 最大回撤百分比 返65净利',[[v[k] for k in 'p group lag id factor start end n w wr net dd reb65'.split()] for v in oi])
checks=rd('out/coverage.csv')
assert len(rows)==677 and len(details)==4740 and len(seven)==7
assert len(rd('out/costs.csv'))==96 and len(rd('out/rolling.csv'))==140
assert all(float(z['net'])<0 for z in [get('S','price',g) for g in ('dev','check','hold')])
assert sum(v[7] for v in seven)==6
snap=data('盘口摘要')
assert len(snap)==4 and all(int(v[10])==0 and int(v[2])==48 for v in snap)
info={'names':names,'periods':groups,'modes':modes,'stats':stats,'curve':curve,'costs':rd('out/costs.csv'),'seven':seven,'gates':decision,'match':control,'roll':combo,'orders':details,'coverage':coverage,'snap':snap,'oi':oi}
css,js=Path('prior/archive/layout.txt').read_text(encoding='utf8').split('<script>')
js=js.split('</script>')[0].replace("a.id==='L'","a.id==='EB'").replace("　L ","　EB ")
js=js.replace("Date.parse(a.start.slice(0,10)+'T00:00:00Z')+(idx-1)*86400000","Date.parse(a.start.slice(0,10)+'T00:00:00Z')+(idx-1)*86400000")
text=Path('template.html').read_text('utf8').replace('@CSS@',css).replace('@DRAW@',js).replace('@DATA@',json.dumps(info,ensure_ascii=False,separators=(',',':'),allow_nan=False))
put('results/订单流与持仓量复核.html',text)
print('PASS HTML report',len(text.encode()),sha(text.encode()))
