from common import *
assert sha(Path('冻结方案.md').read_bytes())=='e9f4d4a6fcb0751004da442d978ae0de16704825b16db9fffb4547f9fc8bbff1'
def edit(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
for path in sorted([*Path('prior/src').glob('*.mjs'),*Path('prior').glob('*.mjs')]):
 n=path.relative_to('prior').as_posix()
 old=s=path.read_text(encoding='utf8')
 s=s.replace("'../archive/","'../../prior/archive/")
 if n=='src/inputs.mjs':
  s=edit(s,"'..','archive'","'..','..','prior','archive'")
  s=edit(s,"export const begin=Date.parse(","const external=process.argv.includes('--hold');\nexport const begin=external?Date.parse('2024-12-01T00:00:00+08:00'):Date.parse(")
  s=edit(s,",until=oos?",",until=external?Date.parse('2025-01-01T00:00:00+08:00'):oos?")
  s=edit(s,'let overlap=0;',"""if(external)chunks.splice(0,chunks.length,[begin,until,path.relative(home,path.resolve('reserve'))]);
let overlap=0;""")
  s=edit(s,'(t<end||unseen&&t===end)','(t<end||(unseen||external)&&t===end)')
  s=s.replace("'../fresh/","'../../prior/fresh/")
 if n=='src/engine.mjs':
  s=edit(s,'for(let t=lo;t<hi;t+=M){',"""const selected=config.pick||signals;
 for(let t=lo;t<hi;t+=M){
  if(config.only&&!pos.size&&t>=config.only.bar+5*M)break;""")
  s=edit(s,'wave&&signals.has(t)','wave&&selected.has(t)')
  s=edit(s,'of signals.get(bar)||[]){','of selected.get(bar)||[]){\n     if(config.only&&c!==config.only)continue;')
 put('lab/'+n,s)
 if s!=old:put('lab/'+n+'.diff',''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),'prior/'+n,'lab/'+n)))
print('PASS build',sha(Path('lab/src/engine.mjs').read_bytes()))
