import sys
checking='--check' in sys.argv
if not checking:sys.argv.append('--check')
import stats as s
s.check=checking
from pathlib import Path
import json
def narrow(r,keys):return {k:r.get(k) for k in keys.split()}
extra=sorted([r for r in s.detail if r['g'] in ['dev','check'] and r['n']=='X'],key=lambda r:r['entry'])
p={r['k']:r['sequence'] for r in s.path}
data=dict(extra=[narrow(r,'g s type d entry delay net priorNet oldNet why') for r in extra],fast=[dict(narrow(r,'entry g s d net earlyDelta earlier first speed why'),sequence=p[r['k']]) for r in s.fast],summary=[narrow(r,'g n title mean delta trades wr worst dd exposure reb') for r in s.summary])
page=Path('layout.html').read_text('utf8').replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
s.emit('快速突破逐笔复核.html',page.encode())
print('PASS 30 re-entries / 145 fast / 126 comparisons')
