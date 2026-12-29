"""Independent algebra and receipt checks. Uses no simulator calls."""
import os,sys,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
if not __debug__:raise RuntimeError("Assertions required")
import numpy as np
from scipy.special import ndtr,ndtri
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7 import runner_v7 as r
assert r.V7_SOURCE_SHA256=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'

def receipt(N):
    jobs=[dict(step=i+3,kind='open',site_id=i+2,x=[i+2],h=3-i,H=3-i,
               probes=[[i+2]],reserved=3-i,committed=1,delivered=1,released=2-i,
               bins=[2],static_block=1,lp_upper_gap=0.,branch_lp_gap=0.,
               exploration_tie=False,support_failure=False,rebuild_interrupt=False) for i in range(3)]
    thin={1:3}
    shared=dict(n_audits=0,n_audit_repeats=0,n_seq_rep=5-N,
                support_failure_count=0,rebuild_interrupt_count=0,
                committed_block_hist=thin,delivered_block_hist=thin,episode_len_hist=thin,
                reserved_block_hist={1:1,2:1,3:1},released_capacity_total=3)
    extra=dict(per_decision=jobs,n_init=2,n_init_unique=2,n_seq_explore=N-2,
               basis_lock_step=None,**shared)
    return dict(budget=5,problem='Het-RZDT2',n_unique_designs=N,n_replications=5-N,
                total_evals=5,total_physical_evals=5,extra=extra,
                config=dict(alloc_mode='stopping',allow_replication=True,horizon_mode='single_job'),**shared)
def audit():
    for n in [2,3,4,5]:
        d=receipt(n)
        r.validate_accounting(d) # published validator accepts all four
        jobs=d['extra']['per_decision']
        names={tuple(j['x']) for j in jobs}
        lower=max(2,len(names))
        assert (n<lower)==(n==2)
        exact=2+sum(j['kind']=='open' for j in jobs)
        assert (n==exact)==(n==5)
    return dict(v7_accepted=[2,3,4,5],basic_lower=3,ids_and_open_flags=5)
def algebra():
    rng=np.random.default_rng(101)
    errs=[]
    for _ in range(500):
        p=rng.dirichlet(np.ones(12))
        N=p.cumsum()[:-1];T=rng.dirichlet(np.ones(12)).cumsum()[:-1]
        w=rng.dirichlet(np.ones(11))
        I=(np.arange(12)[:,None]<=np.arange(11)).astype(float)
        d=w*(T-N)
        V=d@(np.minimum.outer(N,N)-np.outer(N,N))@d
        var=p@(((I-N)@d)**2)
        fast=np.sum(d*d*N+2*d*np.r_[0.,np.cumsum(d*N)[:-1]])-(N@d)**2
        a=(I-N)@d; b=(T-N)@d
        lam=rng.random()
        gain=(((I-N)**2-(I-N-lam*(T-N))**2)@w)
        probs=rng.dirichlet(np.ones(4));q=rng.random(4);prior=q@probs
        factor=lambda v:np.maximum(v-.75,0)/.25
        diff=probs@factor(q)-factor(prior)
        stable=probs@(np.maximum(.75-q,0)/.25 if prior>=.75 else factor(q))
        errs.extend([abs(fast-var),abs(V-var),np.max(abs(gain-(2*lam*a-lam**2*b))),abs(stable-diff)])
        # Necessary marginal upper bounds for partial-tilt feasibility.
        z,t=rng.normal(-1.64,2.,size=(2,100))
        ok=(1-lam)*ndtr(z)+lam*ndtr(t)<=.05
        for u,v in ((z,1-lam),(t,lam)):
            if v>.05: assert np.all(u[ok]<=ndtri(.05/v))
    assert max(errs)<5e-14
    return dict(samples=500,worst=float(max(errs)))
print(json.dumps(dict(receipt=audit(),algebra=algebra()),indent=2))
