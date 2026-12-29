"""Passive v7 tail-score decomposition on a single development history at edd602c.
Usage: python -B V71_Shadow_Replay.py /path/to/repo RZ 100 300
Cases: RZ MG ED Null Skew Spectral. No OOS calls, no change to the v7 policy.
"""
import os,sys,hashlib,json,platform
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
sys.dont_write_bytecode=True
if not __debug__:raise RuntimeError('Assertions required')
import numpy as np,scipy
proj=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
case=sys.argv[2]
seed,B=map(int,sys.argv[3:5])
if seed not in range(100,105) or B not in (300,500,800):raise ValueError('Development only')
src=json.loads((proj/'cluster/fh_hetkg_v7_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
assert src['v7_source_sha256']=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'
for f in list((proj/'s_hetmoo_v7').glob('*.py'))+[proj/x for x in ('s_hetmoo_v3/fh_chv_kg.py','benchmarks/synthetic_suite.py','phase0_tan_errata/problems.py','engineering_cases/ed_staffing_24.py','engineering_cases/microgrid_bess_24.py','data/caiso_2024/caiso_2024_hourly_sp15.csv')]:
    assert hashlib.sha256(f.read_bytes()).hexdigest()==src[f.relative_to(proj).as_posix()]
sys.path.insert(0,str(proj))
from s_hetmoo_v7 import optimizer_v7 as opt, surrogate_v7 as gp
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from benchmarks.synthetic_suite import build_synthetic_suite
names={'Null':'Homo-Null-20','Skew':'HD-Skewed-20','Spectral':'HD-Spectral-30','RZ':'Het-RZDT2'}
problem={'MG':MicrogridBESS24Problem,'ED':EDStaffing24Problem}[case]() if case in ('MG','ED') else build_synthetic_suite()[names[case]]
track={}
def stats(A,B,V,n):
    # Diagnostic with a one-parameter, BIC-scale null score threshold.
    q=np.sqrt(max(V,0.)*np.log(max(n,2)))
    return dict(n=n,num=A,den=B,V_null=V,D_common=2*A-B,
            lambda_raw=np.clip(A/B,0,1) if B else 0.,
            lambda_score=np.clip((A-q)/B,0,1) if B else 0.,
            lambda_threshold=np.clip(A/B,0,1) if A>q and B else 0.)
pre=gp.ConstraintModel.prequential_score_step
fit=gp.ConstraintModel.fit
def log_pre(self,x,y,i=None):
    r=pre(self,x,y,i)
    rec=track[id(self)]
    j=len(self.gauss_states)
    w=self.grid[1]
    def forecast(state,ix,lam):return gp.predictive_cdf(state,self.before[ix],self.grid,self.threshold,self.za,lam)
    N=forecast(self.tilt_state,j,0.)
    T=forecast(self.tilt_state,j,1.)
    G=forecast(self.gauss_states[self.active_var],self.active_var,0.)
    I=((y-self.offset)/self.unit<=self.grid[0])
    d=w*(T-N)
    rec['V']+=float(d@(np.minimum.outer(N,N)-np.outer(N,N))@d)
    rec['G_minus_N']+=float(w@((G-I)**2-(N-I)**2))
    assert abs((self.D_tail-rec['G_minus_N'])-(2*self.num-self.den))<1e-9
    return r
def log_fit(self,*args,**kwargs):
    r=fit(self,*args,**kwargs)
    rec=track.setdefault(id(self),dict(history=[],V=0.,G_minus_N=0.))
    info=stats(self.num,self.den,rec['V'],self.steps)
    rec['history'].append(dict(**info,D_tail=self.D_tail,G_minus_N=rec['G_minus_N'],deployed=self.lambda_t))
    return r
gp.ConstraintModel.prequential_score_step=log_pre
gp.ConstraintModel.fit=log_fit
run=opt.FHHetKGOptimizer(problem,opt.FHHetKGConfig(total_budget=B)).run(seed)
m=run.tail_model
print(json.dumps(dict(case=case,budget=B,seed=seed,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,selected_basis=m.basis,history=track[id(m)]['history']),allow_nan=False))
