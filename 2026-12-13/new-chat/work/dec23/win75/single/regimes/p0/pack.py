import csv,json,zipfile
from pathlib import Path
p=Path(__file__).resolve().parent;lab=p.parent
def read(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines()))
stops=read(lab/'p0audit'/'普通止损归因-合计.csv');trades=read(p/'逐笔记录.csv')
base={(r['合约'],r['开仓北京时间']):r for r in trades if r['方案']=='FXG' and r['本金U']=='100' and r['成本倍数']=='1' and r['延迟分钟']=='0' and r['离场']=='止损'}
rows=[]
for stop in stops:
 r=base[stop['合约'],stop['开仓北京时间']]
 assert abs(float(r['净额U'])-float(stop['止损净额U']))<1e-6
 tags=[]
 if float(r['确认距边界ATR倍数'])>1:tags.append('距边界超1ATR')
 if 0<float(r['距前日极值百分点负为越界'])<float(r['目标幅度%']):tags.append('前日极值过近')
 if int(r['历史覆盖段数'])<2:tags.append('历史波动覆盖不足')
 cells={k:r[k] for k in ['合约','方向','开仓北京时间','平仓北京时间','小时环境','净额U','原量比','确认距边界ATR倍数','目标幅度%','距前日极值百分点负为越界','历史覆盖段数','ADX14']}
 details={k:stop[k] for k in ['最大有利变动R','止损后1小时双达标','至原到期双达标','至原到期窗口内首次达标前含止损最低假设净额U']}
 rows.append({'编号':stop['编号'],**cells,'事前风险标签仅关联':'、'.join(tags) if tags else '三项均未触发',**details})
assert len(rows)==52
with (p/'止损逐笔简表.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
print(len(rows),sum(x['事前风险标签仅关联']=='三项均未触发' for x in rows[:46]))
with zipfile.ZipFile(p/'P0研究与逐笔记录.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for n in ['P0入场与止损研究.html','止损逐笔简表.csv','回放总表.csv','方向与环境.csv','逐笔记录.csv','plan.md','补充实验.md']:z.write(p/n,n)
 for folder in ['p0audit','p0features']:
  for f in (lab/folder).glob('*'):
   if f.suffix in ('.md','.csv'):z.write(f,folder+'/'+f.name)
with zipfile.ZipFile(p/'P0研究与逐笔记录.zip') as z:assert z.testzip()==None
print('ZIP verified',len(z.namelist()),p)