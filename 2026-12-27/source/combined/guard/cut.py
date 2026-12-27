from source import *
src='guard/nov/verify.py'
a=Path(src).read_text('utf8').replace('2022-11-06T','2022-10-07T').replace('2023-01-05T','2022-12-06T').replace('[(START,BEGIN+30*DAY),(BEGIN+30*DAY,END)]','[(START,BEGIN+30*DAY-480*M),(BEGIN+30*DAY-480*M,BEGIN+60*DAY)]')
copy(src,'nov/valid.py',a)
src='guard/input.mjs'
a=Path(src).read_text('utf8').replace('2022-11-06T','2022-10-07T').replace("until=winter?Date.parse('2023-01-05T","until=winter?Date.parse('2022-12-06T")
copy(src,'valid.mjs',a)
src='guard/sim.mjs'
a=Path(src).read_text('utf8').replace("'./input.mjs'","'./valid.mjs'")
assert 'valid.mjs' in a
copy(src,'validSim.mjs',a)
print('PASS cut')
