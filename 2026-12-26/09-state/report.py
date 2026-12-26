from summary import *
def tab(n):
 with Path('results',n+'.csv').open(encoding='utf-8-sig') as fp:return list(csv.reader(fp))[1:]
info=dict(names=names,labels=labels,stats=stats,curve=curve,score=score,seven=seven,groups=z['groups'] if 'groups' in z else json.loads(Path('out/seven.json').read_bytes())['groups'],gates=tg,match=tab('同量抽样对照'),random=tab('随机账户对照'),history=trades)
assert len(info['random'])==2 and len(info['match'])==12
assert round(f(at('check','ER'))-f(at('check','EB')),2)==-61.50
assert all(f(at(g,n))<0 for n in ['V','A','B','C','D','E','R'] for g in ['check','hold'])
assert sum(r[6] for r in tg)==0 and round(f(at('check','R')),2)==-14.52
css,js=Path('prior/archive/layout.txt').read_text(encoding='utf8').split('<script>')
js=js.split('</script>')[0].replace("a.id==='L'","a.id==='EB'").replace("　L ","　EB ")
html=Path('template.html').read_text(encoding='utf8').replace('@CSS@',css).replace('@DRAW@',js).replace('@DATA@',json.dumps(info,ensure_ascii=False,allow_nan=False,separators=(',',':')))
put('results/行情识别复核.html',html)
print('PASS report',len(html.encode()),sha(html.encode()))
