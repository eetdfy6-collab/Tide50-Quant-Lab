from prep import *
for n in ['inputs','source-signals','reference','range','confirm','offers','engine']:
 src='prior/link/'+n+'.mjs'
 s=Path(src).read_text('utf8')
 if n=='inputs':
  s=edit(s,"'..','frozen','base'","'..','prior','frozen','base'")
  s=edit(s,"export const unseen=process.argv.includes('--unseen');","export const extra=process.argv.includes('--extra'),unseen=extra||process.argv.includes('--unseen');")
  s=edit(s,"Date.parse(unseen?'2025-09-01", "Date.parse(extra?'2025-07-01T00:00:00+08:00':unseen?'2025-09-01")
  s=edit(s,"until=unseen?Date.parse", "until=extra?Date.parse('2025-09-01T00:00:00+08:00'):unseen?Date.parse")
  s=edit(s,"[[begin,until,'../../hold']]","[[begin,until,extra?'../../../fresh':'../../hold']]")
 s=s.replace("'../frozen/","'../prior/frozen/")
 if n=='offers':
  s=edit(s,"if(t<a.bar+delay*M||t-a.bar>=5*M)continue;","""const extended=['JX','KX','JR'].includes(mode)&&!(s==='BTCUSDT'&&side<0);
   if(t<a.bar+delay*M||t-a.bar>=(extended?15:5)*M)continue;""")
 if n=='engine':
  s=edit(s,"import {sig} from './confirm.mjs';","import {sig,second,rangeTimes} from '../events.mjs';")
  s=edit(s,"'E','H'].includes(id)","'E','H','R2','V2','LR','LV','JX','KX','JR','B4'].includes(id)")
  s=edit(s,'const filled=new Set();',"""const overlay=['R2','V2','LR','LV','JR'].includes(id),quiet=['V2','LV'].includes(id);
 const longWait=['JX','KX','JR'].includes(id);
 const filled=new Set();""")
  s=edit(s,'let ind,bar,want,prev=100;','let ind,bar,want,prev=100,hasRange=false;')
  s=edit(s,'bar=t;ind=sig.get(t);',"""bar=t;ind=sig.get(t);
   // Skip idle quarters only if no signal could be due. Entry below always uses fully closed bars.
   hasRange=overlay&&rangeTimes.has(t);""")
  s=edit(s,'t-bar<5*M;', 't-bar<(longWait?Q:5*M);')
  s=edit(s,'if(!pos.size&&!want.length&&!queue.size)','if(!hasRange&&!pos.size&&!want.length&&!queue.size)')
  s=edit(s,'if(!pos.size&&!allow&&!queue.size)','if(!hasRange&&!pos.size&&!allow&&!queue.size)')
  s=edit(s,'delay,mode:id});',"""delay,mode:id});
  if(hasRange){
   const rt=Math.floor(t/(5*M))*5*M;
   if(t>=rt+delay*M&&t<rt+5*M){
    for(const c of second.get(rt)||[]){
     if(c.start.R2<lo||quiet&&!c.quiet||config.withoutShort&&c.s==='BTCUSDT'&&c.code.R2<0)continue;
     setups.add(c.s+'/'+rt);
     if(offers.has(c.s)||pos.has(c.s)||queue.has(c.s)||used[c.s]===rt)continue;
     if(rt===bar&&want.includes(c.s))continue;
     offers.set(c.s,c);
    }
   }
  }""")
  s=edit(s,"if((id==='L'||id==='LP'||id==='H'&&ext.method==='L')","if((['L','LP','LR','LV','B4'].includes(id)||longWait||id==='H'&&ext.method==='L')")
  s=edit(s,'let dist=Math.min(.02,Math.max(.008,2*i.atr/sig.get(i.bar)[s].close));',"""if(id==='KX'&&!['wait','range'].includes(kind)&&d*(entry*(1+d*fee)/i.close-1)>-.0022)continue;
   let dist=Math.min(.02,Math.max(.008,2*i.atr/(range?i.close:sig.get(i.bar)[s].close)));""")
  s=edit(s,'origin:ext?.origin??i.bar,','second:!!i.retest,quiet:i.quiet,volratio:i.ratio,firstBounce:i.firstBounce,origin:ext?.origin??i.bar,')
  s=edit(s,'expected:p.expected,box:p.box,','second:p.second,quiet:p.quiet,volratio:p.volratio,firstBounce:p.firstBounce,expected:p.expected,box:p.box,')
 modified(src,'src/'+n+'.mjs',s)
print('PASS engine SHA256',sha(Path('prior/link/engine.mjs').read_bytes()),sha(Path('src/engine.mjs').read_bytes()))
