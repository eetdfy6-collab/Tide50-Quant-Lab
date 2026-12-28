from pathlib import Path
import json,csv,statistics as st,collections as co
p=Path(__file__).resolve().parent
def save(file,rows):
 with (p/(file+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(rows[0].keys()));w.writeheader();w.writerows(rows)
def summarize(a):
 n=len(a);net=sum(r['net']for r in a);fees=sum(r['fee'] for r in a);sl=sum(r['slip']for r in a);gross=sum(r['gross']for r in a);fund=sum(r['fund']for r in a)
 assert abs(gross+fund-fees-sl-net)<1e-6
 return dict(n=n,win=sum(r['net']>0 for r in a),avg=net/n if n else None,net=net,gross=gross,fees=fees,slip=sl,fund=fund)
def diagnose():
 prev=p.parent/'double50';a=[]
 for f in ('y23','y24','month'):
  data=json.loads((prev/(f+'.json')).read_bytes())
  a.extend(i for i in data['trades']if i['n']in ['LGguard','LGimpulse','LGrestore','LGrecross'])
 out=[]
 for key in ['guard','impulse','recross','restore']:
  b=[x for x in a if x['n']=='LG'+key]
  for part in ['all','new','old']:
   c=[t for t in b if part=='all'or (part=='new')==(t['type']==key)]
   if not c:continue
   for reason in ['合计']+sorted(set(t['why']for t in c)):
    v=[t for t in c if reason=='合计'or t['why']==reason]
    out.append(dict(rule=key,subset=part,exit=reason,**summarize(v)))
    if part=='all'and reason=='合计'or part=='new':print(key,part,reason,*[round(q,2)for q in list(summarize(v).values())[:7]])
 save('before',out)
if __name__=='__main__':diagnose()
