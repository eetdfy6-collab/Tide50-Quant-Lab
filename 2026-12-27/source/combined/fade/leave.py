"""For each base and filtered account, suppress the same signal day with largest paired improvement."""
from data import *
import json,csv
with open(dest/'停开集中度.csv',encoding='utf-8-sig')as f:days={i['版本'][0]:i['贡献最大日'] for i in csv.DictReader(f)if i['版本']in('UG','LG')}
assert set(days)=={'U','L'}
p=dest/'skip.mjs';a=p.read_text('utf8')
s=a.replace("['','C','G']","['','G','O','GO']").replace('let pool=[];',f'const omitted={json.dumps(days)};\nlet pool=[];')
s=s.replace(" assert(typeof yes==='boolean');"," if(n.includes('O')&&cn(t).slice(0,10)===omitted[v])yes=false;\n assert(typeof yes==='boolean');")
s=s.replace("read('fade/out/'+label","read('fade/skip/'+label").replace("['U','U2','L','L2']","['U','U2','L','L2','UG','UG2','LG','LG2']").replace("path='fade/skip/'+label+'.json'","path='fade/leave.json'")
assert 'path=\'fade/leave.json\'' in s and s.count('omitted')==2
q=dest/'leave.mjs'
emit(q,s.encode());emit(dest/'leave.mjs.patch',''.join(difflib.unified_diff(a.splitlines(True),s.splitlines(True),p.as_posix(),q.as_posix())).encode())
print('PASS leave build',days)
