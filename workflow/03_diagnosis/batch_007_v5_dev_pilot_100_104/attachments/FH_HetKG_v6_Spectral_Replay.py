"""Read-only Spectral diagnostic on v5 Full actions. From a checkout at d6aa563:
python -B FH_HetKG_v6_Spectral_Replay.py /path/to/repo 102
Only previously run dev seeds 100 to 104 are accepted. Needs NumPy, SciPy and threadpoolctl.
No operational OOS evaluation. Synthetic log-variance targets are accessed only after fitting
the Full trajectory and three alternative constraint forecasters on that frozen trajectory.
"""
import os,sys,hashlib,json
from pathlib import Path
sys.dont_write_bytecode=True
if not __debug__: raise ValueError("Run without -O")
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[name]="1"
import numpy as np
from threadpoolctl import threadpool_limits
from scipy.optimize import minimize
proj=Path(sys.argv[1]).resolve()/"s_hetmoo_2026"
seed=int(sys.argv[2])
if seed not in range(100,105): raise ValueError('Development seeds only')
manifest=json.loads((proj/'cluster/fh_hetkg_v5_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_bytes())
assert manifest['v5_source_sha256']=='06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b'
for name in manifest:
    if name.startswith(('s_hetmoo_v5/','s_hetmoo_v3/fh_chv_kg.py','benchmarks/synthetic_suite.py','phase0_tan_errata/problems.py')):
        assert hashlib.sha256((proj/name).read_bytes()).hexdigest()==manifest[name]
sys.path.insert(0,str(proj))
from benchmarks.synthetic_suite import build_synthetic_suite
from s_hetmoo_v5 import optimizer_v5 as o, surrogate_v5 as s

def run():
    problem=build_synthetic_suite()['HD-Spectral-30']
    ylog=[]
    rebuild={}
    sim=problem.simulate
    original=s.ConstraintModel.fit
    def capture(x,rng):
        y=sim(x,rng)
        ylog.append((x.copy(),y[2]))
        return y
    def observe(self,U,n,y,sse,draws,**kw):
        t=int(n.sum())
        rebuild[t]=(U.copy(),n.copy(),y.copy(),sse.copy(),[a.copy() for a in draws],dict(kw))
        return original(self,U,n,y,sse,draws,**kw)
    problem.simulate=capture
    s.ConstraintModel.fit=observe
    try:
        full=o.FHHetKGOptimizer(problem,o.FHHetKGConfig(total_budget=500)).run(seed)
    finally:
        s.ConstraintModel.fit=original
        problem.simulate=sim
    assert len(ylog)==500 and min(rebuild)==42 and 72 in rebuild
    shadow={key:s.ConstraintModel('spectral',True,problem.tau_e,problem.alpha,
                             "cut_tilt" if key=="cut" else "joint_tilt",key!="gauss")
            for key in ("joint","cut","gauss")}
    idx={}
    for t,(x,y) in enumerate(ylog,1):
        i=idx.setdefault(x.tobytes(),len(idx))
        u=problem.normalize(x)
        for state in shadow.values():
            if t>42:
                state.prequential_score_step(u,y,i)
                state.update(u,y,i)
            if t in rebuild:
                U,n,mean,sse,draws,kw=rebuild[t]
                state.fit(U,n,mean,sse,draws,**kw)
    # One predeclared post-selection test, independent of analytic probes.
    # Keep support, variance map and amplitude, mean geometry, nuisance terms, and locations fixed
    # structurally. Only drop the second L1-type penalty on the selected trend. Magnitude REML
    # integrates location uncertainty. Apply a fixed N(0, 2^2) prior on all standardized
    # retained linear slopes, matching the intercept prior scale; residual prior is unchanged.
    state=shadow['gauss']
    scale=state.states[1].scale
    active=state.states[1].scale.active
    k=1+len(active)
    n,mean,sse=rebuild[500][1:4]
    y=(mean-state.offset)/state.unit
    sy=sse/(state.unit**2)
    def target(x):
        h=scale.A@x
        ll,score,*_=s.reml(state.B[:len(n)],state.d[:len(n)],s.link(h),n,y,sy,score_only=True)
        delta=x.copy()
        delta[0]-=state.a0
        prec=np.ones(len(x))
        prec[:k]=.25
        return .5*delta@(prec*delta)-ll, prec*delta-scale.A.T@(s.link_deriv(h)*score)
    fit=minimize(target,scale.coef,jac=True,method='L-BFGS-B',options={'maxiter':200,'gtol':1e-5,'ftol':1e-12})
    # Keep the identical Gaussian branch decision; no truth-based selection.
    post=fit.x.copy()
    # Identical evaluator-only synthetic probe construction as frozen v3 runner. No optimization below.
    rng=np.random.default_rng(999999)
    probe=np.column_stack([rng.integers(lo,hi+1,size=1000) for lo,hi in zip(problem.x_lower,problem.x_upper)])
    X=problem.normalize(probe)
    truth=2*np.log(problem.true_stds(probe)[:,2])
    result=dict(seed=seed,basis=full.selected_basis,delta=full.basis_delta_pred,nrep=500-full.n_unique_designs)
    for key,state in {'full':full.tail_model,**shadow}.items():
        base=state.predict_log_var(X)[0]
        physical=state.predict_chance(X)[-1]
        rmse=lambda x:float(np.sqrt(np.mean((x-truth)**2)))
        result[key]=dict(base=rmse(base),physical=rmse(physical),branch=state.active,
                       D=float(state.D),D_tail=float(state.D_tail),
                       ntrend=len(state.states[state.active].scale.active))
    h_refit=state._design(X)[2]@post
    pred_refit=s.link(h_refit)+2*np.log(state.unit) if state.active else state.predict_log_var(X)[0]
    result['postselect']=dict(physical=rmse(pred_refit),success=bool(fit.success),
           grad=float(np.max(abs(fit.jac))),active=active.tolist(),
           before=scale.coef[1:k].tolist(),after=post[1:k].tolist())
    if full.selected_basis=='spectral':
        assert abs(result['full']['physical']-result['joint']['physical'])<1e-7
    return result
with threadpool_limits(limits=1):
    print(json.dumps(run()),flush=True)

