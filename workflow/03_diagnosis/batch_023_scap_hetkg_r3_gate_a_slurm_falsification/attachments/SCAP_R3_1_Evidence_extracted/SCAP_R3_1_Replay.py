"""From a verified checkout run python -W error /path/to/SCAP_R3_1_Replay.py path/to/gate_a_r3_imm_summary.json CASE SEED [Full|NoCross|NoSplit]
CASE 0..5 uses the order below. Terminal development evaluation only. No data enter optimizer from the summary."""
import sys,json,hashlib
from pathlib import Path
base=Path.cwd()/'s_hetmoo_2026'
sys.path.insert(0,str(base))
from s_hetmoo_scap import runner
from s_hetmoo_scap.variance_event import gaussian,guard
from s_hetmoo_cov.coverage_dp import realized_utilities,solve_coverage_all_deletions as solve
from benchmarks.synthetic_suite import build_synthetic_suite
import numpy as np
from scipy.special import softmax
tests=[('Microgrid-BESS-24',800),('Het-RZDT2',300),('HD-Nonlin-20',500),('HD-Spectral-30',500),('Homo-Null-20',800),('ED-Staff-24',300)]
name,N=tests[int(sys.argv[2])]
seed=int(sys.argv[3])
arm=sys.argv[4] if len(sys.argv)>4 else 'Full'
assert seed in range(100,105) and arm in ['Full','NoCross','NoSplit']
method='SCAP-C'+('-NoCrossSiteVar' if arm=='NoCross' else '')
if arm=='NoSplit':
    runner.Variance._screen=lambda *args:None
ed,grid=name==tests[5][0],name==tests[0][0]
if ed:
    from engineering_cases.ed_staffing_24 import EDStaffing24Problem
    prob=EDStaffing24Problem()
elif grid:
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
    prob=MicrogridBESS24Problem()
else:
    prob=build_synthetic_suite()[name]
fin={}
prev=runner.report
def capture(a,m,v,e):
    report=prev(a,m,v,e)
    if int(a.n.sum())==N:
        fin.update(a=a,m=m,v=v,e=e,report=report)
    return report
runner.report=capture
o=runner.optimize(runner.BlackBoxProblem(prob,(True,False,False) if ed else None),N,method,seed)
assert sum(a['cost'] for a in o['actions'])==N
a,m,v,e=[fin[k] for k in ['a','m','v','e']]
f,p,sol=fin['report']
assert np.isclose(e.mix_loss,np.log(2)-np.logaddexp(*-e.loss),rtol=0,atol=1.e-9)
# Everything below is evaluated on the frozen, closed trajectory.
src=''.join(f'{x.relative_to(base)}:{hashlib.sha256(x.read_bytes()).hexdigest()}\n' for x in sorted((base/'s_hetmoo_scap').glob('*.py')) if not x.name.startswith('test'))
digest=hashlib.sha256(src.encode()).hexdigest()
ref=json.loads(Path(sys.argv[1]).read_bytes())
record=ref['cells'][name+'|B'+str(N)]['methods']['SCAP-C']
unit=record['hv_raw']/record['hv_disp']/np.prod(prob.hv_ref)
old=digest==ref['certificate']['scap_source_sha256']
ids=np.arange(len(p))
sets={'actual':sol.indices}
if old and grid:
    mu,sd=m.predict(a.u,ids)
    for q in [e.z,2.,2.2]:
        _,pg=gaussian(prob.tau_e,prob.alpha,mu[:,2],sd[:,2],*v.quadrature(a.u,ids),critical=q)
        sets[str(q)]=solve(f,guard(pg,a.n,a.E,ids+1,prob.alpha)).indices
if grid or ed:
    union=np.unique(np.concatenate(list(sets.values()))).astype(int)
    F,ok=np.zeros((len(ids),2)),np.zeros(len(ids),bool)
    if len(union):
        F[union],viol,_=prob.evaluate_oos(a.x_int[union],n_oos=1000,seed=(880000 if ed else 920000)+seed)
        ok[union]=viol<=prob.alpha+1e-9
else:
    F=prob.true_means(a.x_int)[:,:2]
    ok=prob.is_truly_feasible(a.x_int)
def metric(sel):
    score=realized_utilities(F[sel]/prob.hv_ref,ok[sel])
    return dict(U=float(score.u_cov),HV=float(score.h_pos/unit),CVR=float(1-ok[sel].mean()) if len(sel) else 1.,size=len(sel))
res=metric(sol.indices)
loss={}; seq=[];paid=set(); counts={}
for b in o['actions']:
    paid_before=b['site'] in paid
    status='paid' if paid_before else 'new'
    paid.add(b['site'])
    cls=b['kind']+str(b['cost'])
    counts[cls]=counts.get(cls,0)+1
    pg,pt=b['forecast']
    mu,d=b['feature'][:2]
    for y in b['y']:
        bit=y[2]>prob.tau_e
        gain=float(np.log(pt/pg) if bit else np.log((1-pt)/(1-pg)))
        keys=[status,'all','G-clipped' if (pg<=1e-12 or pg>=1-1e-12) else 'G-interior',status+'-'+str(b['cost'])]
        if old and d>0:
            k=sum(x>(prob.tau_e-mu)/d for x in seq)
            keys+=['count-positive' if k else 'count-zero']
        for key in keys:
            loss[key]=loss.get(key,0.)+gain
        if old and b['cost']==1 and d>0:seq.append((y[2]-mu)/d)
assert abs(loss['all']-(e.loss[0]-e.loss[1]))<1.e-8
if old and arm=='Full':
    row=record['per_seed'][str(seed)]
    assert np.allclose([res[k] for k in ['U','HV','CVR']],[row[k] for k in ['u_cov','hv_disp','cvr']],atol=1.e-8,rtol=0)
ans=dict(problem=name,N=N,seed=seed,arm=arm,source=digest,**res,unique=len(ids),pairs=o['n_fresh_pairs'],
    repeat_calls=sum(b['cost'] for b in o['actions'] if b['kind']=='repeat'),blocks=counts,
    arch=None if grid or ed else metric(ids)['HV'],q=float(e.q),wt=float(softmax(-e.loss)[1]),loss_delta=loss,split=[len(t) for t in v.trees],cross=o['cross_site_var_updates'],
    other_reports={k:metric(i) for k,i in sets.items() if k!='actual'})
if name=='Het-RZDT2':
    l=(F[:,0]<.5)&ok
    s=sol.indices
    ans.update(left_sites=int(l.sum()),left_pmax=float(p[l].max(initial=0)),dual=all(metric(s[part[s]])['HV']<res['HV'] for part in [l,~l]))
print(json.dumps(ans))
