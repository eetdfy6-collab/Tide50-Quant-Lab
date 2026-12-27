from stats import *
raw=(root/'layout.html').read_text('utf8')
a=[{k:v for k,v in r.items() if k in ['s','d','entry','exit','g','band','why','net','atrPct','entryPrice','noTrail','lossNet','similar']} for r in main]
b=[r for r in summary if r['segment']=='主样本']
assert len(b)==14 and len(a)==145
save('快速突破逐笔复核.html',raw.replace('RESEARCH_DATA',json.dumps(dict(a=a,b=b),ensure_ascii=False,allow_nan=False,separators=(',',':'))).encode())
print('PASS 145 rows and 14 portfolio summaries')
