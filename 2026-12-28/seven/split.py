from exp import *
for c in [1,2,3]:
 f='fees'+str(c)+'.mjs';s=(root/f).read_text('utf8')
 s=one(s,'function enter(d,s,t,i,r){',"""function enter(d,s,t,i,r){
 if(i.code.B!==d.oneSide)return '方向限制';""")
 s=one(s,'filter(s=>inds[s].code.B&&inds[s].start.B>d.start)','filter(s=>inds[s].code.B===d.oneSide&&inds[s].start.B>d.start)')
 (root/('s'+f)).write_text(s,'utf8')
for tag in sys.argv[2:]or ['dec','y23','y24','month','carry']:
 base=root/(tag+'.mjs');s=base.read_text('utf-8-sig')
 s=s.replace("from './fees","from './sfees")
 s=re.sub('const runs=.*',"const runs=['LGguardLong','LGtripleLong','LGguardShort','LGtripleShort'].flatMap(n=>[n,n+'2',n+'3']);",s)
 s=one(s,"d.cancelled=[];","d.oneSide=d.tag.endsWith('Long')?1:-1;d.tag=d.tag.replace(/Long$|Short$/,'');d.cancelled=[];")
 s=one(s,"new URL('./"+tag+".json',","new URL('./split"+tag+".json',")
 s=s[:s.index(' const extras={};')]+""" const extras={};
""" +s[s.index(' return {orig,extras,signal:'):]
 path=root/('split'+tag+'.mjs');path.write_text(s,'utf8')
 sp.run(['node','--max-old-space-size=5500',str(path),'all','--'+('winter'if tag=='dec'else tag),'--'+dict(y23='jan',y24='janfeb',dec='winter').get(tag,'fresh')],cwd=sys.argv[1],check=True)
