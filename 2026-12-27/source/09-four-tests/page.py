from diagnose import *
def subsetcols(rows,keys):
 return [{j:r[j] for j in keys.split()} for r in rows]
src={idof(i):i for i in tr if i['n']=='A' and i['type']=='fast'}
traced=[dict(i,entry=src[idof(i)]['entry'],d=src[idof(i)]['d'],s=src[idof(i)]['s']) for i in mom if i['n']=='A' and i['first'] and i['g'] in ['dev','check','recent','last','may24']]
data=dict(stats=subsetcols(stats,'g n title mean median wr count worst dd exposure reb profit periods'),ret=subsetcols(detail,'g s d signal net Q L Y YWhy YBP'),extra=recovery,mom=traced)
html=Path('layout.html').read_text('utf8').replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c'))
save('四项P0研究看板.html',html.encode())
print('PASS HTML',len(html.encode()),'bytes')
