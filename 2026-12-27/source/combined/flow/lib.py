from pathlib import Path
import sys
src=Path('waves/audit.py').read_text('utf8')
# Reuse the previous Python checker, independent of the Node simulation engine.
src=src[:src.index('ac=[];tr=[];ev=[];att=[];stat=Counter()')]
src=src.replace("start=tick('2023-07-04' if partial else '2023-05-05')","start=tick('2023-05-05' if partial else '2023-03-06')").replace("if not partial:paths.append(Path('waves/holdMay')","paths.append(Path('waves/holdMay')").replace(" paths.extend(p for", " if not partial:paths.append(Path('flow/march')/(coin+'.json'))\n paths.extend(p for")
src=src.replace("out=Path('waves')","out=Path('flow')")
exec(compile(src,'waves/audit.py','exec'))
if not partial:
 for p in Path('flow/march/raw').glob('ETH*.zip'):
  with ZipFile(p) as z:
   for b in z.read(z.namelist()[0]).splitlines()[1:]:
    k=int(b.split(b',')[-1])
    if start<=k//60000<tick('2023-05-05') and k%60000:offs.add(k//60000-start)
