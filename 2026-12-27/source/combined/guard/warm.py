from clean import *
src='guard/nov/clean.py'
a=Path(src).read_text('utf8').replace(" if any(t-100*60*M"," if t-100*60*M<START:continue\n if any(t-100*60*M").replace("ROOT/'clean.json'","ROOT/'warm.json'")
copy(src,'nov/warm.py',a)
src='guard/cleanSim.mjs'
a=Path(src).read_text('utf8').replace("guard/nov/clean.json","guard/nov/warm.json")
copy(src,'warmSim.mjs',a)
print('PASS 100h available')
