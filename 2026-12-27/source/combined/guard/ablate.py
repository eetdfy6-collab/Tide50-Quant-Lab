from warm import *
(d/'compare').mkdir(exist_ok=True)
for name in ['cleanageBase.mjs','cleanageDouble.mjs']:
 src='guard/'+name
 a=Path(src).read_text('utf8').replace("if(s!=='BTCUSDT'||a.code.B!==1)return true;", """   if(s==='ETHUSDT'&&a.code.B===1){
    if(a.type.B==='fast'&&'FAT'.includes(d.method))return false;
    if(a.type.B==='breakout'&&'LAT'.includes(d.method))return false;
   }
   if(s!=='BTCUSDT'||a.code.B!==1)return true;""")
 assert a!=Path(src).read_text('utf8')
 copy(src,'ab'+name,a)
src='guard/warmSim.mjs'
a=Path(src).read_text('utf8').replace("from './cleanage","from './abcleanage").replace("Array.from('DEVSKCPGBskcpgbUZ')","Array.from('DVFLAT')").replace("v!=='D'&&v!=='Z'&&((v!=='V'&&v!=='U'&&v===v.toUpperCase())||wave.arms.includes('V'))","(v==='V'||v==='T')&&wave.arms.includes('V')")
a=a.replace("if(label!=='winter'){\n const old=read('room/out/'","{\n const old=read('guard/out/'").replace("path='guard/out/'","path='guard/compare/'")
copy(src,'abSim.mjs',a)
print('PASS diagnostic source')
