import sys
from load import *
ps=sys.argv[1]; K=[c['id'] for c in json.load(open('candidates.json'))]
J=[json.loads(l) for f in sorted(glob.glob(f'judgments/{ps}_batch*.jsonl')) for l in open(f) if l.strip()]
bad=[(j['idx'],'keys') for j in J if set(j['scores'])!=set(K)]+[(j['idx'],'pref') for j in J if j['preferred_solution'] not in K+['none']]+[(j['idx'],'score') for j in J if not all(v in(1,2,3,4,5) for v in j['scores'].values())]
print(len(J),'bad',bad,'none&adopt',[j['idx'] for j in J if j['preferred_solution']=='none' and j['adoption']!='no'],'pref&no',[j['idx'] for j in J if j['preferred_solution']!='none' and j['adoption']=='no'])
n=len(J); R=[]
cn=Counter(P[j['idx']]['country'] for j in J)
for k in K:
    four=[j for j in J if j['scores'][k]>=4]; top=[j for j in J if j["preferred_solution"]==k and j["adoption"]!="no"]
    en=sum(k in j['enough'] for j in J)/n
    bc={c:round(sum(P[j['idx']]['country']==c for j in four)/cn[c],3) for c in cn}
    r=dict(id=k,score4=round(len(four)/n,3),mean=round(sum(j['scores'][k] for j in J)/n,2),top=round(len(top)/n,3),yes=sum(j['adoption']=='yes' for j in top),maybe=sum(j['adoption']=='maybe' for j in top),paid=sum(j['payment'] in('monthly','lifetime','paid') for j in top),enough=round(en,3),rank=round(len(four)/n*(1-en),4),by_country=bc,seg=Counter(P[j['idx']]['quota_segment'] for j in top).most_common(4),age={b:round(sum(lo<=P[j['idx']]['age']<hi for j in four)/max(1,sum(lo<=P[j['idx']]['age']<hi for j in J)),2) for b,lo,hi in(('<35',0,35),('35-54',35,55),('55+',55,200))})
    r['pass']=r['score4']>=.30 and r['top']>=.08 and sum(v>=.2 for v in bc.values())>=2; R.append(r)
R.sort(key=lambda r:-r['rank']); json.dump(R,open(f'aggregate/{ps}_ranking.json','w'),ensure_ascii=False,indent=1)
print('adoption',Counter(j['adoption'] for j in J),'pay',Counter(j['payment'] for j in J),'none',sum(j['preferred_solution']=='none' for j in J))
if ps=='pass2': print('shift',Counter(j['opinion_shift'] for j in J))
for r in R: print(r)
