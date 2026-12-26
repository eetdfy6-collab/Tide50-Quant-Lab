from common import *
s=Path('src/engine.mjs').read_text('utf8')
s=replace(s,'   if(ordinary&&config.turn){',"""   // Extra diagnostic only. Precedence for a simultaneous unfilled proposal is fixed too.
   if(config.oneSide&&([...pos.values()].some(p=>p.d===d)||submitted.some(a=>a[0].d===d)))continue;
   if(ordinary&&config.turn){""")
s=replace(s,"     close(p,approx,t+M-1,", """     const bound=config.wick==='bad'?(d>0?z[3]:z[2]):config.wick==='clip'?Math.min(z[2],Math.max(z[3],approx)):approx;
     close(p,bound,t+M-1,""")
change('src/engine.mjs','src/bound.mjs',s)
