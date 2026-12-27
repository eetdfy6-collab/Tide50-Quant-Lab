"""Allow second offsets in daily archive boundaries. The five target minutes still have to match minute bars."""
from pathlib import Path
import sys,hashlib
a=Path('fade/fetch.py').read_text('utf8').split("if __name__==")[0]
a=a.replace('assert day<=first<=last<day+86400000','assert day-60000<=first<day+60000 and day+86340000<=last<day+86460000')
exec(compile(a,'fade/fetch.py','exec'))
days=dates()
work=sys.argv[1:] or list(days)
for d in work:
 if (folder/(d+'.json')).exists():continue
 assert d in days
 try:print(pull(d),flush=True)
 except Exception as ex:print('unavailable',d,str(ex)[:120],flush=True)
