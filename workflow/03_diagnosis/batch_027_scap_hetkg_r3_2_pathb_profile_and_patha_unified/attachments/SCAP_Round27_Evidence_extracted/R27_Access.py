"""Measure access support on recorded Round 26 menus only. No candidate, optimizer or simulator is run."""
from collections import Counter
from pathlib import Path
import os,sys,json,gzip
import numpy as np
root=Path(os.getenv('SCAP_ROOT','R27')).resolve()
db=root/'workflow/03_diagnosis'
sys.path.insert(0,str(root/'s_hetmoo_2026'))
from s_hetmoo_cov.coverage_dp import solve_coverage_all_deletions as solve
def read(i,s):
    f=next(db.glob(f'batch_026*/attachments/*/r26data/trace_{i}_{s}.json.gz'))
    return json.load(gzip.open(f))['steps']
out={}
for i in (1,5):
    o=out[i]={}
    total=Counter()
    for s in range(100,105):
        counts=Counter()
        for q in read(i,s):
            f,p,paid=map(np.asarray,(q['f'],q['p'],q['paid']))
            b=q['base']
            assert abs(solve(f[paid],p[paid]).value-b)<1e-12
            H,m=q['H'],len(f)
            counts['states']+=1
            positive=active=False
            for a in q['menu']:
                j=a%m
                if paid[j]:continue
                r=1+a//m
                counts['fresh']+=1
                J=paid.copy()
                J[j]=True
                value=solve(f[J],p[J]).value-b
                assert value>=-1e-12
                if value>1e-12:
                    assert p[j]>.75
                    positive=True
                    counts['positive']+=1
                    if H>=2*r:
                        active=True
                        counts['positive_k2']+=1
            counts['any_positive']+=int(positive)
            counts['any_positive_k2']+=int(active)
            if paid[q['short']%m]:
                counts['paid_short_leader']+=1
                counts['paid_any_positive']+=int(positive)
                counts['paid_any_positive_k2']+=int(active)
        o[s]=counts
        total.update(counts)
    print(i,total,o[102])
    o['all']=total
Path('R27_Access.json').write_text(json.dumps(out,indent=2)+'\n')
