"""One-change diagnostic on retained jobs only. No source edits. Uses the published dev evaluator after search.
No omission, timing, LP or production certification. Do NOT use the logged omission bounds of the modified arm.
"""
import os,sys,hashlib,json
from dataclasses import replace
from pathlib import Path
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np, scipy
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7_1 import runner_v7_1 as r,optimizer_v7_1 as o,allocation_v7_1 as a
assert r.V71_SOURCE_SHA256=='3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134'
case,seed,B,arm=sys.argv[2:6];seed=int(seed);B=int(B);r.check_seed(seed)
assert B in (300,500,800) and arm in ('base','latent')
name={'ED':'ED-Staff-24','MG':'Microgrid-BESS-24','RZ':'Het-RZDT2','SK':'HD-Skewed-20'}[case]
p=r._build_problem(name)
orig=a.build_tables
def latent(h,H,existing,openings,*args,**kwargs):
    t=orig(h,H,existing,openings,*args,**kwargs)
    f,_,front,pos,fac,ref,_=t.detail
    paid=np.array([k!='open' for k,i in t.indices])
    data=[existing if b else openings for b in paid]
    v=np.array([d[1][i] for d,(k,i) in zip(data,t.indices)])
    assert np.array_equal(f,np.array([d[0][i] for d,(k,i) in zip(data,t.indices)]))
    sd=np.sqrt(v[:,None,:])
    A=a._area(f,sd,front,pos)
    la=a._log_area(f,sd,front,pos,A)
    area=np.repeat(A,h+1,axis=1)
    la=np.repeat(la,h+1,axis=1)
    log_L=la[:,t.grid.t]+a._log(fac)
    peak=log_L.max()
    shift=float(peak) if np.isfinite(peak) and peak < -27. else 0.
    L=np.exp(log_L-shift) if shift else area[:,t.grid.t]*fac
    L0=np.where(paid,L[:,0],0.)
    G,lg=a._forward(t.grid,t.P,L,L0,t.log_P,log_L,shift)
    lg[L0>0]+=shift
    zero=np.full((len(f),h),-np.inf)
    e=a._paid_gains(t.grid,t.P,t.pi,t.beta,area,L0>0,G,lg,shift,log_diff_area=zero,log_area=la,log_P=t.log_P)
    assert np.isfinite(G).all() and (G>=-1e-11).all()
    return replace(t,L=L,L0=L0,G=G,log_G=lg,log_shift=shift,log_L=log_L,log_area=la,log_step_area=zero,
                   detail=(f,np.repeat(sd,h,axis=1),front,pos,fac,ref,area),martingale_error=e)
if arm=='latent':o.build_tables=latent
out=o.FHHetKGOptimizer(p,o.FHHetKGConfig(total_budget=B)).run(seed)
jobs=out.extra['per_decision']
result=dict(case=case,B=B,arm=arm,seed=seed,numpy=np.__version__,scipy=scipy.__version__,unique=out.n_unique_designs,
         path=hashlib.sha256(json.dumps([(j['x'],j['delivered']) for j in jobs]).encode()).hexdigest(),
         episodes=len(jobs),nrec=len(out.recommended_x),nadm=out.n_admitted,fb=int(out.n_admitted==0),
         lam=out.extra['lambda_final'],support=out.extra['support_failure_count'],interrupt=out.extra['rebuild_interrupt_count'],
         paid_repeat_calls=sum(j['delivered'] for j in jobs if j['kind']=='replicate'),
         open_extra=sum(j['delivered']-1 for j in jobs if j['kind']=='open'),seconds=out.wall_time_sec,
         elapsed=out.extra['wall_breakdown'])
x=np.unique(out.recommended_x,axis=0)
if case in ('ED','MG'):
    d=r.frozen._oos_metrics(p,[x],1000,r.OOS_OFFSETS[name]+seed)[0]
    result.update(hv=d['oos_hv_strict'],cvr=d['oos_cvr_strict'],utility=d['u_beta'],oos=int(d['oos_evals']))
else:
    d=r.frozen._synthetic_metrics(p,[x],None)[0]
    result.update(hv=d['hv_ratio'],cvr=d['cvr'],utility=d['u_beta'],oos=0)
print(json.dumps(result,allow_nan=False))

