from pathlib import Path
import hashlib,sys,difflib
here=Path(__file__).resolve().parent
base=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here/'bundle'
p=base/'inputs/code/rules.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='634cd9058de9f5ae4d08eb92434684f9e4e76a734e23adb6158c100f6bb7e13f'
s=p.read_text(encoding='utf8')
def change(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
change('export function derive(rows,hour,volumes){',"""// Standalone research copy. The volume gate runs after price screening on both passes.
export const VARIANTS=['fixed','tiered','surge','aligned'];
export function floorRatio(v,mode,canRelax=true){
 if(!VARIANTS.includes(mode))throw Error('未知入场模型');
 if(!canRelax||mode==='fixed')return .0033;
 if(mode==='surge')return v>=3?.0025:.0033;
 return v>=5?.002:v>=3?.0025:v>=2?.0028:.0033;
}
function fourHourAligned(hour,bar,trend){
 const cutoff=Math.floor(bar/14400000)*14400000;
 const candles=hour.filter(v=>(v[0]+3600000)%14400000===0&&v[0]+3600000<=cutoff).slice(-24);
 if(candles.length!==24||!candles.every((v,j)=>v[0]+3600000===cutoff-(23-j)*14400000))return false;
 const ma=ema(candles);
 return trend*(candles.at(-1)[4]-ma.at(-1))>0&&trend*(ma.at(-1)-ma.at(-4))>0;
}
export function derive(rows,hour,volumes,mode='tiered'){""")
change(" if(atr/close<.0033)return wait('波幅不足');",""" // First pass must not reject a valid low-volatility candidate before volume has been requested.
 if(atr/close<floorRatio(Infinity,mode))return wait('波幅不足');""")
change(" if(volumeRatio==null)return {...wait('等待成交量'),needsVolume:true};",""" const relax=mode==='tiered'||(breakout&&(mode==='surge'||(mode==='aligned'&&fourHourAligned(hour,bar,trend))));
 if(atr/close<floorRatio(Infinity,mode,relax))return wait('波幅不足');
 if(volumeRatio==null)return {...wait('等待成交量'),needsVolume:true};
 info.minAtr=floorRatio(volumeRatio,mode,relax);
 if(atr/close<info.minAtr)return wait('放量不足以降低波幅要求');""")
s=s.replace('v>=3?.0025:.0033','v>=3 ? .0025 : .0033').replace('v>=5?.002:v>=3?.0025:v>=2?.0028:.0033','v>=5 ? .002 : v>=3 ? .0025 : v>=2 ? .0028 : .0033')
for n,txt in [('adaptive.mjs',s),('rules.diff',''.join(difflib.unified_diff(p.read_text(encoding='utf8').splitlines(True),s.splitlines(True),'rules.mjs','adaptive.mjs')))]:
 dst=here/n
 if not dst.exists():dst.write_bytes(txt.encode('utf8'))
 assert dst.read_bytes()==txt.encode('utf8')
 print(n,dst.stat().st_size,hashlib.sha256(dst.read_bytes()).hexdigest())
