from pathlib import Path
import sys,csv,json
def rows(name):return list(csv.DictReader(open('results/'+name+'.csv',encoding='utf-8-sig')))
template=Path('view.html').read_text('utf8')
data=[rows('summary'),rows('orders'),[r for r in rows('accounts') if r['g']=='month']]
b=template.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':'))).encode()
p=Path('results/限价研究看板.html')
if '--check' not in sys.argv:p.write_bytes(b)
assert p.read_bytes()==b
print('PASS dashboard',len(b))
