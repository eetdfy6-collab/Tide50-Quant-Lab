from common import *
assert sha(Path('成交不确定性.md').read_bytes())=='68964b5d868bc095595850b5eef72aa37dcb800e2b5995532865845fe9439355'
s=Path('src/engine.mjs').read_text('utf8')
s=replace(s,'   attempt.fill=t;',"""   if(config.accept&&!config.accept(s,d,p.signal))continue;
   attempt.fill=t;""")
change('src/engine.mjs','src/thin.mjs',s)
