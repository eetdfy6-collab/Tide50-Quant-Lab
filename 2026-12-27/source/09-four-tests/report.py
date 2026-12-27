from pathlib import Path
import csv,sys
table={(i['g'],i['n']):i for i in csv.DictReader(Path('results/整户对照.csv').open(encoding='utf-8-sig'))}
def show(h,fields):
 body=['|'+h+'|','|---|'+'---:|'*len(fields)]
 for n in 'AFRQULYHXGTM':
  values=[]
  for field in fields:
   g,k=field.split('.')
   row=table[g.rstrip('2'),n+('2' if g.endswith('2') else '')]
   value=float(row[k])
   values.append(str(int(value)) if k in ['count','enough'] else f'{value:.2f}'+('%' if k in ['dd','wr','exposure'] else ''))
  body.append('|'+n+' '+table['main',n]['title']+'|'+'|'.join(values)+'|')
 return '\n'.join(body)
doc=Path('研究报告模板.md').read_text('utf8')
for k,txt in [
 ('MAIN',show('版本|笔数|净胜率|平均每笔|净额合计|期末均值|最大回撤|持仓时间|双倍均值',['main.count','main.wr','main.per','main.net','main.mean','main.dd','main.exposure','main2.mean'])),
 ('MONTH',show('版本|笔数|净胜率|平均月末|月末中位|最差月末|最大回撤|返费后均值|够 40 单|双倍均值',['month.count','month.wr','month.mean','month.median','month.worst','month.dd','month.reb','month.enough','month2.mean'])),
 ('SIDE',show('版本|2025 主段|2026 主段|2024 年 5 月|2024 年 6–12 月|12 月前半月|12 月 16–25 日',['dev.mean','check.mean','may24.mean','early.mean','recent.mean','last.mean']))]:
 assert doc.count('__'+k+'__')==1
 doc=doc.replace('__'+k+'__',txt)
p=Path('四项P0研究报告.md')
if '--check' not in sys.argv and not p.exists():p.write_bytes(doc.encode())
assert p.read_bytes()==doc.encode()
print('PASS report',len(doc.encode()),'bytes')
