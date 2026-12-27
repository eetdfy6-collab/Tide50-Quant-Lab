from analyse import *
page=(home/'layout.html').read_text('utf8')
assert page.count('DATASET')==1
data={'month':rowsort([r for r in ac if r['g']=='month']),'s':[r for r in summary if r['group']=='主样本'],'a':[r for r in attrib if r['group']=='主样本' and r['n']=='A' and r['kind']!='both_breaks'],'y':[r for r in yp if r['批次'] in gs0]}
dump('回踩与反手研究.html',page.replace('DATASET',json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)).encode())
print('PASS monthly dashboard',len(data['month']),len(data['y']))
