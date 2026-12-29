"""Targeted development canaries only. Run from the patched repository root.
python -W error SCAP_R3_Contrasts.py path/to/stage2a_r2_summary.json CASE ARM
CASE runs from 0 to 5 as in SCAP_R3_Canary. These were selected using R2 outcomes.
ARM can be Full, NoCrossSiteVar, NoSplit. Cases 6..9 are C for cases 0,3,4,5.
This is an exploratory matched extension after viewing the six cases.
"""
import hashlib,json,sys
from pathlib import Path
root=Path.cwd()/'s_hetmoo_2026'
sys.path.insert(0,str(root))
from s_hetmoo_scap import runner
from s_hetmoo_cov.coverage_dp import realized_utilities
from benchmarks.synthetic_suite import build_synthetic_suite
from scipy.special import softmax
import numpy as np
cases=[('HD-Nonlin-20',500,103,'A'),('HD-Spectral-30',500,100,'A'),
       ('HD-Spectral-30',500,100,'C'),('Homo-Null-20',800,104,'A'),
       ('HD-Skewed-20',500,100,'A'),('Microgrid-BESS-24',800,102,'A')]
cases += [(*cases[i][:3],'C') for i in (0,3,4,5)]
name,B,seed,route=cases[int(sys.argv[2])]
arm=sys.argv[3]
assert arm in ('Full','NoCrossSiteVar','NoSplit')
if arm=='NoSplit':
    runner.Variance._screen=lambda *args: None
method='SCAP-'+route+('-NoCrossSiteVar' if arm=='NoCrossSiteVar' else '')
grid=name=='Microgrid-BESS-24'
if grid:
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
    prob=MicrogridBESS24Problem()
else:
    prob=build_synthetic_suite()[name]
fin={}
old=runner.report
def capture(a,model,var,event):
    snap=old(a,model,var,event)
    if a.n.sum()==B:
        fin.update(a=a,var=var,event=event,snap=snap)
    return snap
runner.report=capture
out=runner.optimize(runner.BlackBoxProblem(prob),B,method,seed)
a,e,var,sol=fin['a'],fin['event'],fin['var'],fin['snap'][2]
assert sum(z['cost'] for z in out['actions'])==B
assert np.isclose(e.mix_loss,np.log(2)-np.logaddexp(*-e.loss),rtol=0,atol=1e-9)
# Frozen terminal outputs precede all reference, test bank and R2 reads.
if grid:
    F,v,_=prob.evaluate_oos(a.x_int,n_oos=1000,seed=920000+seed)
    ok=v<=prob.alpha+1e-9
else:
    ok=prob.is_truly_feasible(a.x_int)
    F=prob.true_means(a.x_int)[:,:2]
f=F/prob.hv_ref
sel=sol.indices
full=realized_utilities(f,ok)
report=realized_utilities(f[sel],ok[sel])
summary=json.loads(Path(sys.argv[1]).read_bytes())['cells'][f'{name}|B{B}']['methods']['SCAP-'+route]
unit=summary['hv_raw']/summary['hv_disp']/np.prod(prob.hv_ref)
print(json.dumps(dict(arm=arm,cross=out["cross_site_var_updates"],problem=name,N=B,seed=seed,route=route,unique=len(f),splits=[len(t) for t in var.trees],
    tests=var.tests.tolist(),q=float(e.q),wT=softmax(-e.loss)[1],paid_feasible=int(ok.sum()),reported=len(sel),
    archive_HV=full.h_pos/unit,report_HV=report.h_pos/unit,U=float(report.u_cov),
    cvr=float(1-ok[sel].mean() if len(sel) else 1.),seconds=out['wall_time_sec'])))
