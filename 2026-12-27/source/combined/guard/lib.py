from pathlib import Path
base=Path('room/lib.py').read_text('utf8')
extra=Path('guard/out/winter.json').exists()
if extra:
 base=base.replace("exec(compile(src,",r"""src=src.replace("tick('2023-01-05'","tick('2022-10-07'").replace(' paths.extend(p for'," paths.append(Path('guard/nov')/(coin+'.json'))\n paths.extend(p for").replace(' for x in (m,v):assert np.array_equal'," valid[tick('2022-12-06')-start:tick('2023-01-05')-480-start]=False\n for x in (m,v):assert np.array_equal")
exec(compile(src,""").replace("['flow/march','waves/holdMay']","['flow/march','waves/holdMay','guard/nov']")
exec(compile(base,'room/lib.py','exec'))
out=Path('guard')
