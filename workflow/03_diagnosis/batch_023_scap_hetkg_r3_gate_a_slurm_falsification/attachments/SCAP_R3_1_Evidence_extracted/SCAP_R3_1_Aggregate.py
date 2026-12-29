"""Usage from the unpacked evidence folder: python -W error SCAP_R3_1_Aggregate.py runs [NEW.csv]"""
import csv,json,sys
from pathlib import Path
from statistics import mean
root=Path(sys.argv[1])
rows=[]
for variant,folder,n,digest in [
  ('R3 Immediate','r31base',8,'c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2'),
  ('Fixed','r31one',50,'51f059b3179398677ad4f7d748277045da5359a0fcc6198485a5ee4dbf573807'),
  ('Adaptive','r31two',37,'68762d221669f60cd1933dea7434e446f4f1d52dffd8e371217716f1ff765665')]:
    obs={}
    for path in sorted((root/folder).glob('*.json')):
        j,s,arm=path.stem.split('-')
        d=json.loads(path.read_bytes())
        key=(int(j),int(s),arm)
        if (key in obs or d['source']!=digest or d['seed']!=int(s) or d['arm']!=arm or int(s) not in range(100,105)
            or (arm=='NoCross' and d['cross']!=0) or sum(int(k[-1])*v for k,v in d['blocks'].items())!=d['N']):
            raise ValueError(str(path))
        obs[key]=d
        rows.append({'variant':variant, 'case':j,**{k:d.get(k) for k in (
         'problem','N','seed','arm','source','U','HV','CVR','size','arch','dual','left_sites','left_pmax','unique','pairs','repeat_calls','q','wt','cross')},
         'splits_G':d['split'][2],'splits_all':sum(d['split']),**{k:d['blocks'].get(k,0) for k in ('init1','init3','mandatory2','open1','open2','repeat1','repeat2')},
         **{'loss_G_minus_T_'+k:d['loss_delta'].get(k,0.) for k in ['all','G-clipped','new','paid']}})
    if len(obs)!=n: raise ValueError(folder)
    print(variant,n)
    for j in range(6):
        a=[d for (case,s,m),d in obs.items() if case==j and m=='Full']
        if not a: continue
        print(j,len(a),*(k+'='+str(round(mean(x[k] for x in a),7)) for k in ('U','HV','CVR','arch','unique','pairs','repeat_calls','q') if a[0][k]!=None),
              'service',sum(x['HV']>0 for x in a),'dual',sum(x.get('dual',False) for x in a),'G-splits',sum(x['split'][2] for x in a))
    if folder=='r31base':
        for q in obs[0,100,'Full']['other_reports']:
            subset=[obs[0,i,'Full']['other_reports'][q] for i in range(100,105)]
            print('frozen',q,'service',sum(d['HV']>0 for d in subset),'U',mean(d['U'] for d in subset),'CVR',mean(d['CVR'] for d in subset))
        continue
    gaps=[]
    for j in (0,2,3):
        g=[obs[j,s,'Full']['U']-obs[j,s,'NoCross']['U'] for s in range(100,105)]
        gaps.append(g)
        print(j,'Full minus NoCross',mean(g),'positive',sum(t>0 for t in g))
    u=list(map(mean,zip(*gaps)))
    print('3-cell',mean(u),'min LOSO',min(mean(u[:i]+u[i+1:]) for i in range(5)),'by seed',u)
if len(sys.argv)>2:
    with Path(sys.argv[2]).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
