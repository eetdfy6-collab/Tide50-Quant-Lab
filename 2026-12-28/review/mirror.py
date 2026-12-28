from pathlib import Path
import sys,json,re,subprocess as sp
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
def gen(name):
 z=(p/(name+'.mjs')).read_text(encoding='utf8')
 z=re.sub('const runs=.*',"""const runs=['LGguard','LGstrong','LGdown','LGdeep','LGbounce','LGbouncevol','LGdrift','LGbilateral','LGaligned'].flatMap(n=>[n,n+'2']);""",z)
 # Each trade is independently evaluated by the standard fill, sizing, exits and costs.
 z=z.replace(' const wasOff=i.code.B===1', ' const wasOff=i.code.B===1')
 k="  if(wasOff){"
 assert z.count(k)==1
 z=z.replace(k,"""
  if(s==='ETHUSDT'&&!wasOff&&cl<cprev2()&&ph.at(-1)[4]<ph.at(-5)[4]&&cl<day){
    const base=Math.min(...q.map(m=>m[3])),support=Math.min(...window.map(m=>m[3]),...q.filter(m=>m[0]>=cut).map(m=>m[3]));
    const sell=(key,kind,price)=>{
     if(extras[key]?.[s]&&extras[key][s]!==orig[s])return;
     extras[key]??={...orig};extras[key][s]={...i,code:{B:-1},type:{B:kind},start:{B:t},edges:{B:price}};
    };
    if(cl<base&&l[1]-cl>=.5*a&&cl-l[3]<=.25*a&&ratio(t-Q)>=3){
      sell('down','impulse',base);
      if(cl<support){
       sell('deep','impulse',base);sell('bilateral','impulse',base);
       if(i.trend<0&&plans['BTCUSDT'].trend<0)sell('aligned','impulse',base);
      }
    }
    if(i.trend<0&&cl<base&&q[3][4]>q[0][1]&&ratio(t-Q)>=2)sell('drift','renew',base);
    if(cl<l[1])for(let j=1;j<=4&&t-lo>j*Q;j++){
     const bar=r.at(-1-j),u=Math.floor(bar[0]/H)*H;
     const past=hr[s].filter(w=>w[0]+H<=u).slice(-24);
     const price=Math.min(...past.map(k=>k[3]),...r.filter(k=>k[0]>=u&&k[0]<bar[0]).map(k=>k[3]));
     if(bar[4]>=price||bar[1]<price||cl>=price||l[2]<price-.25*a||l[2]>price+.5*a)continue;
     if(r.some(k=>k[0]>bar[0]&&k[0]<l[0]&&k[2]>=price-.25*a))continue;
     sell('bounce','touch',price);if(ratio(bar[0])>=3)sell('bouncevol','touch',price);
     break;
    }
  }
  function cprev2(){return r.at(-5)[4];}
  if(wasOff){""")
 z=z.replace("emit('strong','impulse',hourHigh);","emit('strong','impulse',hourHigh);emit('bilateral','impulse',hourHigh);if(i.trend>0&&plans[pairs.find(k=>k!==s)].trend>0)emit('aligned','impulse',hourHigh);")
 z=z.replace("new URL('./'+label+'.json',","new URL('./s'+label+'.json',").replace("new URL('./oct.json',","new URL('./soct.json',")
 (p/('s'+name+'.mjs')).write_text(z,encoding='utf8')
for tag in sys.argv[2:] or ['y23','y24','month']:
 target='oct' if tag=='oct' else 'month'
 gen(target)
 sp.run(['node','--max-old-space-size=5500',str(p/('s'+target+'.mjs')),'all','--'+('winter'if tag=='oct'else tag),'--'+dict(y23='jan',y24='janfeb',oct='winter').get(tag,'fresh')],cwd=lab,check=True)
