"""Passive Full B800. No additional draws, OOS, or change in policy."""
import sys,os,json,hashlib
from pathlib import Path
for k in ('OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np,scipy
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7_1 import runner_v7_1 as r,optimizer_v7_1 as o
assert r.V71_SOURCE_SHA256=='3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134'
case,seed=sys.argv[2],int(sys.argv[3]); r.check_seed(seed)
p=r._build_problem({'ED':'ED-Staff-24','MG':'Microgrid-BESS-24','RZ':'Het-RZDT2'}[case])
old=o.stopping_plan
simulate=p.simulate
plans={}
draw=[]
def observe(t,H,mode):
    plan=old(t,H,mode)
    if np.isfinite(plan.log_Q):
        j=plan.job
        plans[len(draw)]=(t.detail[0][j].copy(),t.P[j,0].copy(),t.P[j,t.grid.CHILD[0]].copy() if t.grid.h>=2 else None)
    return plan
def sim(x,rng):
    y=simulate(x,rng);draw.append(y.copy());return y
o.stopping_plan=observe
p.simulate=sim
out=o.FHHetKGOptimizer(p,o.FHHetKGConfig(total_budget=800)).run(seed)
jobs=out.extra['per_decision']
rows=[]
for j in jobs:
    i=j['step']-1
    row=dict(kind=j['kind'],num=j['delivered'],step=i+1,first=int(j['x'][0]),bins=j['bins'])
    if i in plans:
        f,q,T=plans[i]
        sign=(draw[i][:2]/np.asarray(p.hv_ref)>f).astype(int)
        row.update(sign=sign.tolist(),probs=q.tolist(),nextprobs=T[j['bins'][0]].tolist() if T is not None else None)
    else:assert j['exploration_tie']
    rows.append(row)
print(json.dumps(dict(seed=seed,case=case,B=800,numpy=np.__version__,scipy=scipy.__version__,
    path=hashlib.sha256(json.dumps([(j['x'],j['delivered']) for j in jobs]).encode()).hexdigest(),
    unique=out.n_unique_designs,nadm=out.n_admitted,init=out.n_init_evals,lam=out.extra['lambda_final'],
    support=out.extra['support_failure_count'],interrupt=out.extra['rebuild_interrupt_count'],
    elapsed=out.extra['wall_breakdown'],levels=out.extra['first_by_level'] if case=='RZ' else {},rows=rows),allow_nan=False))
