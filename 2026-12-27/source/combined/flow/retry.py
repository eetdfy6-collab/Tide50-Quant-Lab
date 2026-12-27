from days import tape,base,ordered
from pathlib import Path
import sys,io
s=Path('flow/tape.py').read_text('utf8').split("if __name__==")[0]
s=s.replace('110*1024*1024','160*1024*1024').replace('900000000','1600000000').replace('timeout=40','timeout=110')
exec(compile(s,'flow/tape.py','exec'))
urls=tape.urls
for d in (sys.argv[1:] or ordered):
 if (base/(d+'.json')).exists():continue
 try:print(d,pull(d),flush=True)
 except Exception as e:print('error',d,repr(e));raise
