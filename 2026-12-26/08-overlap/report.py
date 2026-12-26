from analyse import *
def data(n):
 with open('reports/'+n+'.csv',encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
k={'label':labels,'chart':chart,'stats':stats,'month':monthly,'gates':gates,'cost':cash,'risk':gaps,'signal':joint,'windows':data('首月风险'),'hist':history,'tally':data('月度成本检查'),'unit':data('等权每笔')}
assert len(k['windows'])==36 and len(k['hist'])==3296
assert not any(v[6] or v[9] for v in gates)
assert all(x['type']=='range' for x in book('J','new'))
assert 9.65<val(get('W'),'end')<9.67 and won(book('W'))==43
assert round(val(get('J'),'rangeNet'),2)==-168.00
assert sum(r['reason']=='END' for r in book('W','new'))==2
css,draw=Path('archive/layout.txt').read_text('utf8').split('<script>')
draw=draw.split('</script>')[0].replace("a.id==='L'","a.id==='EB'").replace("　L ","　EB ")
html=Path('template.html').read_text('utf8').replace('@CSS@',css).replace('@DRAW@',draw).replace('@DATA@',json.dumps(k,ensure_ascii=False,allow_nan=False,separators=(',',':')))
write('reports/震荡与双币复核.html',html)
print('PASS report',len(html.encode()),sha(html.encode()))
