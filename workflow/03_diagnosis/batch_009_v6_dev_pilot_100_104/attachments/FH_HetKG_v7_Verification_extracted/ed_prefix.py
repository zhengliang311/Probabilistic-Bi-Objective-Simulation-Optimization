"""ED-Staff-24 matched-prefix diagnostics on FH-HetKG v6 at 5865618.
Run with python -B <this_script.py> /path/to/checkout > prefix_results.json.
Dev seeds 100 through 104, no actions after t=36, no OOS or blind data.
In-memory diagnostics only. Source files are not modified.
"""
import os, sys, json, hashlib, platform
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
for k in ('OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
import scipy
from threadpoolctl import threadpool_limits
if not __debug__:
    raise ValueError("Assertions required")
root = Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
sys.path.insert(0,str(root))
man=json.loads((root/'cluster/fh_hetkg_v6_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
source={p.relative_to(root).as_posix():digest(p) for p in (root/'s_hetmoo_v6').glob('*.py')}
sha=hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert sha==man['v6_source_sha256']=='7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018'
for k in ['benchmarks/synthetic_suite.py','engineering_cases/ed_staffing_24.py','phase0_tan_errata/problems.py']:
    assert digest(root/k)==man[k]
from s_hetmoo_v6 import optimizer_v6 as opt, surrogate_v6 as gp
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
assert digest(root/'s_hetmoo_v5/surrogate_v5.py')=='7895d58ddfba4f572013e6f5337063a25617bb168253988714649c74309ee3cb'
from s_hetmoo_v5 import surrogate_v5 as oldgp

def capture(seed, anchor):
    """Follow optimizer_v6.run through the prefix, at the same B=800."""
    assert seed in range(100,105)
    prob=EDStaffing24Problem()
    cfg=opt.FHHetKGConfig(total_budget=800,anchor_mode=anchor)
    sim,rng,_=map(np.random.default_rng,np.random.SeedSequence(seed).spawn(3))
    measure=gp.projection_lattice(prob)
    init=opt._initial(prob,cfg,rng,measure)
    assert len(init)==36
    X=np.zeros((30,24),int)
    n=np.zeros(30)
    index={}
    mean,sse=np.zeros((2,30,3))
    draws=[[] for _ in range(30)]
    pairs=[]
    anchors=[]
    for x in init:
        i=index.setdefault(x.tobytes(),len(index))
        X[i]=x
        y=prob.simulate(x,sim)
        diff=y-mean[i]
        if n[i]:
            anchors.append(i)
            pairs.append(diff)
        n[i]+=1
        mean[i]+=diff/n[i]
        sse[i]+=diff*(y-mean[i])
        draws[i].append(y[2])
    assert len(index)==30 and len(anchors)==6 and sse[:,0].sum()==0
    return prob,measure,prob.normalize(X),n,mean,sse,draws,pairs,anchors

original=gp.stationary_fit
def alter(mode,c):
    # Perturb only the amplitude log-priors in both isotropic and ARD stages.
    # Keep *all* v6 starts, bounds, pivots, KKT rules and variance fitting.
    def wrapper(fun,*args,**kwargs):
        if fun.__qualname__!='fit_kernel.<locals>.loss' or mode=='both':
            return original(fun,*args,**kwargs)
        def changed(p):
            value,g=fun(p)
            if mode in ('no_sf','neither','total'):
                value -= .5*(p[0]/3.)**2
                g[0] -= p[0]/9.
            if mode in ('no_sl','neither','total'):
                value -= .5*((p[1]+2.5)/3.5)**2
                g[1] -= (p[1]+2.5)/12.25
            if mode=='total':
                # Penalize log mean prior point variance across the input measure.
                amp=np.exp(p[:2])*np.array([1.,c])
                log_amp=np.log(amp.sum())
                value += .5*(log_amp/3.)**2
                g[:2] += log_amp/9.*amp/amp.sum()
            return value,g
        return original(changed,*args,**kwargs)
    return wrapper

def fit(data,mode):
    prob,measure,U,n,mean,sse,draws,pairs,anchors=data
    bank=[gp.ResponseGP(proj_U=measure),gp.ResponseGP(proj_U=measure),
          gp.ConstraintModel(tau=prob.tau_e,alpha=prob.alpha,proj_U=measure)]
    c=np.mean((measure-U.mean(0))**2)
    with patch.object(gp,'stationary_fit',alter(mode,c)):
        for k,model in enumerate(bank):
            model.fit(U,n,mean[:,k],sse[:,k],draws if k==2 else None)
    f,_,_,pi=opt._predict(bank,np.asarray(prob.hv_ref))[:4]
    inside=(f<1.).all(axis=1)
    assert inside.any() and not any(m.active_var or m.active_tail for m in bank)
    models=[]
    for m in bank:
        sf,sl=np.exp(m.params[:2])
        info=m.ard_history[0]
        models.append(dict(sf=sf,sl=sl,sl_contribution=c*sl,
                           iso_ard_source=info['source'],failed_phases=[k for k,p in info['phases'].items() if not p['qualified']],
                           eta_init=m.a0,noise_median=np.median(m.predict()[2]),n_pivots=len(m.pivot_ids)))
    tail=bank[2]
    assert not tail.active_tail
    if not tail.tilt_state.fallback:
        with patch.object(tail,'active_tail',True), patch.object(tail,'active_state',tail.tilt_state):
            pi_t=tail.predict_chance()[0]
    else:
        pi_t=pi
    return dict(models=models,max_pi_box=pi[inside].max(),n_in_box=int(inside.sum()),n_eligible=int((inside & (pi>=.75)).sum()),
                always_tilt_max_pi_box=pi_t[inside].max(),tilt_fallback=bool(tail.tilt_state.fallback),
                always_tilt_n_eligible=int((inside & (pi_t>=.75)).sum()))

def oldfit(data):
    # Fit v5 laws on exactly the same v6 box data. v5 default is joint tilt.
    prob,measure,U,n,mean,sse,draws,pairs,anchors=data
    bank=[oldgp.ResponseGP(),oldgp.ResponseGP(),oldgp.ConstraintModel(tau=prob.tau_e,alpha=prob.alpha)]
    for k,model in enumerate(bank):
        model.fit(U,n,mean[:,k],sse[:,k],draws if k==2 else None)
    f,_,_,pi=opt._predict(bank,np.asarray(prob.hv_ref))[:4]
    inside=(f<1.).all(axis=1)
    return dict(sf=np.exp(bank[2].params[0]),sl=np.exp(bank[2].params[1]),
                max_pi_box=pi[inside].max(),n_eligible=int((inside & (pi>=.75)).sum()))


def run():
    records=[]
    for anchor in ('farthest','opt_var'):

        for seed in range(100,105):
            data=capture(seed,anchor)

            records.append(dict(anchor=anchor,seed=seed,v5_on_same_data=oldfit(data),dup_ids=data[-1],paired_differences=np.asarray(data[-2]).tolist(),
                fits={mode:fit(data,mode) for mode in ['both','no_sl','no_sf','neither','total']}))
    summaries={}
    for a in ('farthest','opt_var'):
        rows=[r for r in records if r['anchor']==a]
        obs=np.vstack([r['paired_differences'] for r in rows])
        stats={'raw_paired_diff_wait_logp90_corr':np.corrcoef(obs[:,1:].T)[0,1]}
        for mode in rows[0]['fits']:
            fits=[r['fits'][mode] for r in rows]
            stats[mode]=dict(avg_m2_sl=np.mean([f['models'][2]['sl'] for f in fits]),
                             mean_max_pi_box=np.mean([f['max_pi_box'] for f in fits]),
                             mean_tilt_max_pi_box=np.mean([f['always_tilt_max_pi_box'] for f in fits]),
                             n_seeds_eligible=sum(f['n_eligible']>0 for f in fits),
                             n_seeds_tilt_eligible=sum(f['always_tilt_n_eligible']>0 for f in fits))
        summaries[a]=stats
    return dict(summary=summaries,scope='ED-Staff-24, B=800, t0=36. Local paired prefixes only, no sequential actions, no OOS, no confirmation.',
                modes='both = v6; no_sl = remove log sl prior; no_sf = remove log sf prior; neither = remove both; total = penalty 0.5*[log(sf+c*sl)/3]^2. All v6 bounds and numerical rules retained. Models ordered cost, mean wait, transformed p90.',
                python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,v6_source_sha256=sha,records=records)
if __name__=='__main__':
    with threadpool_limits(limits=1):
        print(json.dumps(run(),indent=2,allow_nan=False))
