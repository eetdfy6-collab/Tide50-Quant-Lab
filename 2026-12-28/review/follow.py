from pathlib import Path
import sys,re,subprocess as sp
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
def edit(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
for file in ['shortBase.mjs','shortDouble.mjs']:
 y=(p/file).read_text(encoding='utf8')
 y=y.replace("const n=++d.entries;", """if(kind==='impulse'&&dir<0&&s==='ETHUSDT'){
   if(['regime','doublegate'].includes(d.tag)&&!d.pass(s,i.bar,t,dir,'fast')){d.used[s]=i.bar;return '环境不匹配';}
   if(d.tag==='quiet'&&Object.keys(d.positions).length){d.used[s]=i.bar;return '已有仓';}
  }
  const n=++d.entries;""",1)
 y=edit(y,'entry*(1+dir*dist*2)',"entry*(1+dir*dist*(d.tag==='triple'?3:d.tag==='quad'?4:2))")
 y=edit(y,"else if(dir*(px-p.take)>=0&&quotes[s].trade&&fillExit(p,quotes[s].trade).net>=p.goal)exit(d,s,t,'主动止盈');","""else if((()=>{
    const val=fillExit(p,quotes[s].trade).net;
    if(d.tag!=='trail')return dir*(px-p.take)>=0&&val>=p.goal;
    if(p.trail==null&&dir*(px-p.take)>=0&&val>=p.goal)p.trail=val;
    if(p.trail==null)return false;
    p.trail=Math.max(p.trail,val);
    return val>=p.goal&&val<=p.trail*.75;
   })())exit(d,s,t,'主动止盈');""")
 old='d.status[s]=enter(d,s,t,a,rules[s]);'
 y=edit(y,old,"""if(d.tag==='confirm'&&a.type.B==='impulse'&&a.code.B===-1){
     ok(!d.chk&&s==='ETHUSDT');d.used[s]=a.bar;d.chk={due:a.bar+6*M,a};
    }else """+old)
 y=edit(y,'if(offers.has(s)&&!d.positions[s]){',"""if(s==='ETHUSDT'&&d.chk?.due===t){
    const a=d.chk.a;delete d.chk;ok(a.bar+6*M===t&&!offers.has(s));
    if(!d.positions[s]&&d.closedPrice(s,t-M)<a.floor&&quotes[s].price<a.floor)
      d.status[s]=enter(d,s,t,a,rules[s]);
   }
   if(offers.has(s)&&!d.positions[s]){""")
 (p/('a'+file)).write_text(y,encoding='utf8')
def gen(file):
 z=(p/('s'+file+'.mjs')).read_text(encoding='utf8').replace("from './short","from './ashort")
 z=re.sub("const runs=.*","const runs=['LGguard','LGdeep','LGregime','LGbtclow','LGdoublegate','LGquiet','LGconfirm','LGtriple','LGquad','LGtrail'].flatMap(n=>[n,n+'2']);",z)
 z=edit(z,"sell('deep','impulse',base);sell('bilateral','impulse',base);","""sell('deep','impulse',base);
       for(const k of ['regime','quiet','confirm'])sell(k,'impulse',base);
       extras.confirm[s].floor=support;
       if(ph.at(-1)[4]<Math.min(...ph.slice(-5,-1).map(b=>b[3])))for(const k of ['btclow','doublegate'])sell(k,'impulse',base);""")
 z=z.replace("if(!testBox&&!maybe&&!d.watch","if(!testBox&&!maybe&&!d.chk&&!d.watch").replace("new URL('./s'+label+'.json',","new URL('./a'+label+'.json',").replace("new URL('./soct.json',","new URL('./aoct.json',")
 (p/('a'+file+'.mjs')).write_text(z,encoding='utf8')
for tag in sys.argv[2:] or ['y23','y24','month','oct']:
 target='oct' if tag=='oct'else 'month'
 gen(target)
 sp.run(['node','--max-old-space-size=5500',str(p/('a'+target+'.mjs')),'all','--'+('winter'if tag=='oct'else tag),'--'+dict(y23='jan',y24='janfeb',oct='winter').get(tag,'fresh')],cwd=lab,check=True)

