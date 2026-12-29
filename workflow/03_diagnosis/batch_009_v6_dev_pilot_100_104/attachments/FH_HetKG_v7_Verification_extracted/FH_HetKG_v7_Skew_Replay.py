"""Prequential loss decomposition on pinned v6 dev histories only.
Usage: python -B FH_HetKG_v7_Skew_Replay.py /path/to/repo 103
Uses Python 3, NumPy, SciPy and threadpoolctl. Does not train on truth.
At end of the run, evaluates the conditional expected score differences
at the forecasts actually issued. No out-of-sample simulation is performed.
"""
import os, sys, json, hashlib
from pathlib import Path
sys.dont_write_bytecode=True
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import scipy
from threadpoolctl import threadpool_limits
if not __debug__: raise RuntimeError('Please use assertions')
base=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
seed=int(sys.argv[2])
if seed not in range(100,105): raise ValueError('Development seeds only')
manifest=json.loads((base/'cluster/fh_hetkg_v6_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
for f in [*(base/'s_hetmoo_v6').glob('*.py'),base/'benchmarks/synthetic_suite.py']:
    assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest[f.relative_to(base).as_posix()]
assert manifest['v6_source_sha256']=='7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018'
sys.path.insert(0,str(base))
from s_hetmoo_v6 import optimizer_v6 as opt, surrogate_v6 as s
from benchmarks.synthetic_suite import build_synthetic_suite
p=build_synthetic_suite()['HD-Skewed-20']
assert p.constraint_noise_dist=='shifted_exp'
before=s.ConstraintModel.prequential_score_step
bank={'box':[], 'spectral':[]}
def collect(m,x,y,i):
    out=before(m,x,y,i)
    # Repeat the two predictive computations with exactly the same pre-update state.
    a,b=[s.predictive_cdf(m.all_states[j],m.before[j],m.grid,m.threshold,m.za)
         for j in (m.active_var,-1)]
    t,w=m.grid
    ym=(y-m.offset)/m.unit
    bank[m.basis].append((p.denormalize_to_int(x),t*m.unit+m.offset,w,a,b,ym<=t,
                          int(i==m.m),int(m.active_tail),int(m.tilt_state.fallback)))
    return out
s.ConstraintModel.prequential_score_step=collect
try:
    with threadpool_limits(limits=1):
        result=opt.FHHetKGOptimizer(p,opt.FHHetKGConfig(total_budget=500)).run(seed)
finally:
    s.ConstraintModel.prequential_score_step=before
# Use only the final bank, whose own pre-lock and post-lock scores v6 accumulates.
X,t,w,a,b,obs,new,tilt,fallback=map(np.array,zip(*bank[result.selected_basis]))
mu,sd=p.true_means_and_stds(X)
truth=-np.expm1(-np.maximum(0.,1+(t-mu[:,2,None])/sd[:,2,None]))
def diff(o):return w*((a-o)**2-(b-o)**2)
actual,drift=diff(obs),diff(truth)
assert abs(actual.sum()-result.extra['prequential_D_tail'])<1e-10
def split(M):
    return {'total':float(M.sum()),'event_half':float(M[:,-1].sum()),'grid_half':float(M[:,:-1].sum()),
            'new':float(M[new==1].sum()),'rep':float(M[new==0].sum())}
print(json.dumps(dict(seed=seed,basis=result.selected_basis,observations=len(X),new=int(new.sum()),
    tilt_in_final_bank_before_observation=int(tilt.sum()),joint_fallback_count_across_draws=int(fallback.sum()),
    deployed_tail_switches=result.extra['tail_switch_count'],active_tail_final=bool(result.tail_model.active_tail),
    actual=split(actual),predictable_drift_on_visited_points=split(drift),realized_innovation=split(actual-drift),
    runtime={'python':sys.version.split()[0],'numpy':np.__version__,'scipy':scipy.__version__}),allow_nan=False))
