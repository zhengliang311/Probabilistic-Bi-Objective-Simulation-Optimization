"""Recompute the descriptive parent vs five external baselines from a pinned CSV."""
import csv,sys
from pathlib import Path
from decimal import Decimal as D
externals=['BoTorch-qLogNEHVI','MORBO-c','SAASBO-cMOO','SK-MOO-MOCBA','hetGP-cParEGO']
things=['SHetKG',*externals]
fields=[('hv_mean','hv',1),('u_beta_mean','u',1),('cvr_mean','cvr',-1)]
data={}
with Path(sys.argv[1]).open(encoding='utf-8-sig') as f:
 for r in csv.DictReader(f):
    if r['method'] not in things:continue
    assert int(r['n_seeds'])==5
    key=r['problem'],int(r['budget'])
    panel=data.setdefault(key,{})
    assert r['method'] not in panel
    panel[r['method']]=r
assert len(data)==17
out=[]
for (p,b),panel in sorted(data.items()):
    assert sorted(panel)==sorted(things)
    row=dict(problem=p,budget=b)
    for col,tag,s in fields:
        better=max(externals,key=lambda m:s*D(panel[m][col]))
        v0=D(panel['SHetKG'][col])
        ve=D(panel[better][col])
        row['parent_'+tag]=v0
        row['best_external_'+tag]=ve
        row['external_'+tag+'_name']=better
        row['parent_wins_'+tag]=int((v0-ve)*s>0)
    row['parent_wins_all']=int(all(row['parent_wins_'+k] for k in ['hv','u','cvr']))
    row['parent_seconds']=panel['SHetKG']['wall_time_sec_mean']
    out.append(row)
with Path(sys.argv[2]).open('w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(out[0]))
    wr.writeheader()
    wr.writerows(out)
print('Strict cell wins', {k:sum(d['parent_wins_'+k] for d in out) for k in ['hv','u','cvr','all']})
