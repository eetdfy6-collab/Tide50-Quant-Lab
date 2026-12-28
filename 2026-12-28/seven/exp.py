from pathlib import Path
import json,sys,re,subprocess as sp
root=Path(__file__).resolve().parent
src=root.parent/'review'
modes={'guard':'原版 2R','triple':'候选 3R','allow':'恢复受限多单','lift':'回撤后收复均线','dry':'缩量回撤再收复','sweep':'回撤刺破前低再收复','wash':'日低假跌破','relay':'弱币追赶','mixlong':'三类多单合并','bank':'2R 后回撤到 1.5R','breadth':'2R 时双币不同步止盈','lagbase':'原版延后一分钟','lagwide':'3R 延后一分钟'}
def one(s,k,v):
 assert s.count(k)==1,(s.count(k),k)
 return s.replace(k,v)
def make():
 for c in [1,2,3]:
  f='fees'+str(c)+'.mjs'
  s=(src/f).read_text('utf8')
  s=one(s,"({guard:2,half:2.5,triple:3,plus:3.5,quad:4})[d.tag]","(['guard','lagbase'].includes(d.tag)?2:3)")
  s=one(s,"const a=inds[s],v=d.arm;", "const a=inds[s],v=d.arm; if(d.tag==='allow'&&a.code.B===1)return true;")
  s=one(s,'delay:1,mode:',"delay:['lagbase','lagwide'].includes(d.tag)?2:1,mode:")
  s=one(s,"if(d.tag!=='trail')return", """if(['bank','breadth'].includes(d.tag)){
      const progress=dir*(px/p.entry-1)/p.dist;
      if(progress>=2&&val>=p.goal){
       p.paid=true;
       if(d.tag==='breadth'&&!d.sync(t,dir))return true;
      }
      if(d.tag==='bank'&&p.paid&&progress<=1.5&&val>=p.goal)return true;
    }
    if(d.tag!=='trail')return""")
  (root/f).write_text(s,encoding='utf8')
def run(tag,lab):
 dec=tag=='dec'
 s=(root/'decbase.mjs'if dec else src/('test'+('month'if tag=='carry'else tag)+'.mjs')).read_text(encoding='utf8')
 s=re.sub('const runs=.*',"const runs="+str(['LG'+k for k in modes])+".flatMap(n=>[n,n+'2',n+'3']);",s)
 s=s[:s.index(' const extras={};')]+"""
 const extras={};
 if(t>lo)for(const s of pairs){
   const i=orig[s];if(i.code.B)continue;
   const a=i.atr,r=plans[s].rows,ph=plans[pairs.find(k=>k!==s)].rows;
   const l=r.at(-1),b=r.at(-2),c=l[4];
   if(!a||a/c<.0025||a/c>.015||c<=l[1])continue;
   const vol=bar=>[0,5,10].reduce((v,k)=>v+x[s].v.get(bar+k*M)[5],0);
   const other=pairs.find(k=>k!==s),top=hr[s].at(-24)[1],up=c>top,peer=ph.at(-1)[4];
   const support=Math.min(...r.slice(-5,-1).map(z=>z[3]));
   const mid=r.slice(-17,-1).reduce((v,z)=>v+z[4]/16,0);
   const put=(name,type,edge)=>{
     if(extras[name]?.[s]&&extras[name][s]!==orig[s])return;
     extras[name]??={...orig};
     extras[name][s]={...i,code:{B:1},type:{B:type},edges:{B:edge},start:{B:t}};
   };
   if(up&&i.trend>0&&b[4]<mid&&c>mid&&peer>=ph.at(-5)[4]){
    put('lift','renew',mid);put('mixlong','renew',mid);
    const prev=Array.from({length:20},(_,j)=>vol(t-(j+3)*Q)).sort((a,b)=>a-b);
    if(vol(b[0])<(prev[9]+prev[10])/2)put('dry','renew',mid);
    if(l[3]<support&&c>support)put('sweep','renew',Math.max(support,mid));
   }
   const cut=Math.floor((t-Q)/H)*H;
   const low=Math.min(...hr[s].filter(z=>z[0]+H<=cut).slice(-24).map(z=>z[3]),...r.slice(-4,-1).filter(z=>z[0]>=cut).map(z=>z[3]));
   if(l[3]<low&&c>low&&peer>ph.at(-1)[1]){
     put('wash','touch',low);put('mixlong','touch',low);
   }
   if(up&&peer>hr[other].at(-24)[1]&&peer/ph.at(-5)[4]-c/r.at(-5)[4]>=a/c&&c>b[2]){
     put('relay','release',b[2]);put('mixlong','release',b[2]);
   }
 }
""" +s[s.index(' return {orig,extras,signal:'):]
 s=one(s,"d.path='U';","d.sync=(t,dir)=>pairs.every(k=>dir*(closed(k,t)-closed(k,t-H))>0);d.path='U';")
 s=re.sub("new URL\\('\\./risk[a-z0-9]+.json',","new URL('./"+tag+".json',",s)
 if tag=='carry':
  s=one(s,"for(const batch of intervals)if(batch[0]==='month')","for(const batch of intervals)if(batch[0]==='carry')")
 target=root/(tag+'.mjs');target.write_text(s,encoding='utf8')
 sp.run(['node','--max-old-space-size=5700',str(target),'all','--'+('winter'if dec else tag),'--'+dict(y23='jan',y24='janfeb',dec='winter').get(tag,'fresh')],cwd=lab,check=True)
if __name__=='__main__':
 make()
 for tag in sys.argv[2:]or ['y23','y24','month','carry']:run(tag,sys.argv[1])
