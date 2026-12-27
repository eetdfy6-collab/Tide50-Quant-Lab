from pathlib import Path
import sys,difflib
d=Path('waves')
a=(d/'study.mjs').read_text('utf8')
b=a.replace("['D','H','I','E','T','S','F','A','B','Y','P']","['D','B','Z','K','Q','U','W']")
b=b.replace(" const arms=!active?", " let arms=!active?")
b=b[:b.index(' data.trials.push(')]+""" arms=arms.includes('B')?'B'+(first-formed>=120*M?'Z':'K'):
     active&&count===4?'Q'+(narrow&&depths[1]<depths[0]?'U':'W'):'';
""" + b[b.index(' data.trials.push('):]
b=b[:b.index("if(label!=='holdMay'){")]+"""{
 const old=read('waves/out/'+label+'.json');
 for(const n of ['D','D2','B','B2']){
""" + b[b.index('  const test=r=>r.n===n;'):]
b=b.replace("path='waves/out/'","path='waves/extra/'")
for name,s in [('extra.mjs',b),('extra.mjs.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'waves/study.mjs','waves/extra.mjs')))]:
 f=d/name
 if '--generate' in sys.argv:f.write_bytes(s.encode())
 assert f.read_bytes()==s.encode()
(d/'extra').mkdir(exist_ok=True)
