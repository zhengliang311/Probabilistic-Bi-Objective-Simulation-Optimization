"""Run inside the unpacked evidence folder. No repository required."""
from collections import Counter
from pathlib import Path
from statistics import mean
import json,csv,sys
root=Path('measurements')
def read(p):return json.loads(p.read_bytes())
def require(x,where):
    if not x: raise ValueError(where)
hashes={'A':'71e40b4ceeeaccb49fa492df995daf5e56fa89643e113018dd88e02984441982',
        'B':'555307d5668750621b21e52adfcbfe5bd9a00abad59da48e26a2d5e3ab093006',
        'C':'581d24f34e288519345c3b43b3521343912346dc3a49fa32755f7455331ae567'}
rows=[]
for a in hashes:
    for j in ([1,5,2,0] if a!='C' else [1,5]):
        cases=[read(root/'screens'/a/f'{j}-{s}-Full.json') for s in range(100,105)]
        for x,s in zip(cases,range(100,105)):
            require(x['arm']=='Full' and x['seed']==s and x['source']==hashes[a],x)
            require(sum(int(k[-1])*v for k,v in x['blocks'].items())==x['N'],x)
            rows.append(dict(design=a,case=j,**{k:x.get(k) for k in ('problem','N','seed','U','HV','CVR','size','arch','dual','unique','pairs','repeat_calls','q','wt','split','source')}))
        u,h,c=[mean(x[k] for x in cases) for k in ('U','HV','CVR')]
        arch=mean(x['arch'] for x in cases) if j in [1,2] else None
        dual=sum(x['dual'] for x in cases) if j==1 else None
        service=sum(x['HV']>0 for x in cases)
        if j==1: ok=h>=.96 and dual>=4
        if j==2: ok=arch>=.98 and c<=.1
        if j==5: ok=u>=.15 and service==5
        if j==0: ok=u>0 and c<=.25 and service>=4
        print(a,j,cases[0]['problem'],'PASS' if ok else 'FAIL','U',u,'HV',h,'CVR',c,'service',service,'arch',arch,'dual',dual)
require(len(rows)==50,'record count')
if len(sys.argv)>1:
    with Path(sys.argv[1]).open('x',newline='') as h:
        w=csv.DictWriter(h,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
print('First disagreement states')
forks=sorted((root/'forks').glob('*.json'))
require(len(forks)==12,'fork count')
for p in forks:
    x=read(p)
    l,r=x['left'],x['right']
    require(x['found'] and l['executed']!=r['executed'],p)
    for y in (l,r):
        for key in ('reveal_funded','reveal_executed'):
            a=y[key]
            require(min(a['access'],a['information'])>=-1e-10 and abs(a['total']-a['access']-a['information'])<1e-10,key)
        for key in ('funded_L','funded_R'):
            a=y[key]
            require(abs(a['gain']-a['paid_risk']-a['new_risk']-a['discovery'])<1e-10,key)
    print(p.stem,'paid calls',x['t'],l['executed'],r['executed'],'revelation',l['reveal_executed']['total'],r['reveal_executed']['total'])
print('Linux channel runs')
for arm in ['CombinedAdaptive','F2_O2_exact','P4_O2_exact']:
    data={p.stem.split('-')[-1]:read(p) for p in (root/'channel').glob(arm+'-*.json')}
    for x in data.values():
        require(x['case']==2 and x['seed']==102 and sum(q[1] for q in x['trajectory'])==500,arm)
    pairs=[('both','none')]
    if arm=='P4_O2_exact': pairs+=[('G','none'),('obj','none'),('both','obj')]
    for a,b in pairs:
        x,y=data[a],data[b]
        pos=next((r[0] for r,t in zip(x['trajectory'],y['trajectory']) if r!=t),None)
        print(arm,a,'minus',b,'DU',x['u_cov']-y['u_cov'],'first difference',pos,'crossings',x['commits'])
with open('SCAP_R3_2_Contrasts.csv',newline='') as f:
    rows=list(csv.DictReader(f))
require(len(rows)==40,'NoSplit contrasts')
for a in dict.fromkeys(x['arm'] for x in rows):
    d=[r for r in rows if r['arm']==a]
    print(a,'DU, discovery, omission saved, charge saved',*[mean(float(x[k]) for x in d) for k in ('delta_u','discovery_gain','omission_saved','charge_saved')])
