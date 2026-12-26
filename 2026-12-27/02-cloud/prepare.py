from pathlib import Path
from hashlib import sha256
import difflib
for k in ('A','B','A2','B2'):
    path=Path(k);path.mkdir(exist_ok=True)
    for f in Path('reference').glob('*.mjs'):
        v=f.read_text('utf8');old=v
        if k.startswith('B') and f.name=='candidate.mjs':
            assert v.count('if(last[2]>=level){')==1
            v=v.replace('if(last[2]>=level){',"""if(orig.hitAt===undefined){
   if(last[2]>=level)queue.set(s,{...orig,hitAt:t});
   continue;
  }
  if(t>orig.hitAt&&last[4]<last[1]&&last[4]<level){""")
        if k.endswith('2') and f.name=='engine.mjs':
            assert v.count('F=.0005,SL=.0006;')==1
            v=v.replace('F=.0005,SL=.0006;','F=.001,SL=.0012;')
        if v!=old:(path/(f.name+'.patch')).write_bytes(''.join(difflib.unified_diff(old.splitlines(True),v.splitlines(True),str(f),str(path/f.name))).encode())
        file=path/f.name
        file.write_bytes(v.encode('utf8') if v!=old else f.read_bytes())
        assert file.read_text('utf8')==v
        if f.name in ('candidate.mjs','engine.mjs'):print(k,file,sha256(file.read_bytes()).hexdigest())
