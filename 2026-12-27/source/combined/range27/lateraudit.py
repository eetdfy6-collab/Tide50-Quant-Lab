from pathlib import Path
p=Path('range27/audit.py').read_text('utf8')
p=p.replace("['recent','carry','years','y23','y24']","['carry','years','y23','y24']").replace("out/'out'/","out/'confirm'/").replace("i==t+(2 if r['n'].startswith('LGD')else 1)","i==t+6").replace("assert n[2]in ('BMRD'if c['range']else 'BN')","""assert c['range'] and n[2]in 'WF'
     if n[2]=='F':
      for val in (bars[r['s']][0][key[1]+4,3],bars[r['s']][0][key[1]+6,0]):
       assert c['dir']*(val-c['close'])>0 and c['dir']*(c['mid']-val)>0""").replace("prefix='另段'if winter else ''","prefix='确认'")
exec(compile(p,'range27/audit.py','exec'))
