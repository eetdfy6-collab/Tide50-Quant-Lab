from pathlib import Path
import sys
present=Path('room/jan/BTC.json').exists() and Path('room/out/jan.json').exists() and '--old' not in sys.argv
a=Path('waves/audit.py').read_text('utf8')
src=a[:a.index('ac=[];tr=[];ev=[];att=[];stat=Counter()')]
src=src.replace("start=tick('2023-07-04' if partial else '2023-05-05')","start=tick('2023-01-05' if present else '2023-03-06')").replace(" paths.extend(p for", " paths.append(Path('flow/march')/(coin+'.json'))\n if present:paths.append(Path('room/jan')/(coin+'.json'))\n paths.extend(p for")
src=src.replace("out=Path('waves')","out=Path('room')")
exec(compile(src,'waves/audit.py','exec'))
off={s:set() for s in bars}
for folder in ['flow/march','waves/holdMay']+(['room/jan'] if present else []):
 for p in Path(folder,'raw').glob('*.zip'):
  with ZipFile(p) as z:
   for b in z.read(z.namelist()[0]).splitlines()[1:]:
    k=int(b.split(b',')[-1])
    if start<=k//60000 and k%60000:off[p.name[:3]+'USDT'].add(k//60000-start)
