from source import copy,Path
src='room/sim.mjs';b=Path(src).read_text('utf8')
b=b[:b.index("if(label==='month')")]+"""assert(label==='main'&&until>=dt('2026-12-26'));
intervals.push(['recent',dt('2026-12-01'),dt('2026-12-26')]);
"""+b[b.index('const micro='):]
b=b[:b.index("if(label!=='jan')")]+b[b.index("assert(!data.orders.length);const output="):]
b=b.replace("path='room/out/'+label+'.json'", "path='room/out/recent.json'").replace("e.finish(d,hi,meta.g==='last'?'10 天到期':label==='month'?'月末结算':'15 天到期')","e.finish(d,hi,'25 天到期')")
for k in ('Base','Double'):
 f='room/age'+k+'.mjs';base=Path(f).read_text('utf8')
 copy(f,'recent'+k+'.mjs',base.replace('[10,15,28,29,30,31]','[10,15,25,28,29,30,31]'))
copy(src,'recent.mjs',b.replace("'./age","'./recent"))
print('PASS recent')
