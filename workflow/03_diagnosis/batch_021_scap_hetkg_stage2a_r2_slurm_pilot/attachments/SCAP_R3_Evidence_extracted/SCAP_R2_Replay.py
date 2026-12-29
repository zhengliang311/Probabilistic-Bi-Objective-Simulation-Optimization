"""Optional independent replay of the six pinned development R2 traces.
Run from repository root BEFORE applying the patch, with the certified R2 summary as argv[1].
The second argument is a case number 0..5. No evaluation labels are used during optimization.
"""
import sys, json, hashlib
from pathlib import Path
root=Path.cwd()/'s_hetmoo_2026'
sys.path.insert(0,str(root))
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
s=''.join(f'{f.relative_to(root)}:{sha(f)}\n' for f in sorted((root/'s_hetmoo_scap').glob('*.py')) if not f.name.startswith('test'))
if hashlib.sha256(s.encode()).hexdigest()!='36db81197412d0e56523f8d84195d1e405158bcb2c89909e933b22e8a2f70247':
    raise ValueError('This replay expects the original R2 core')
from s_hetmoo_scap import runner
from s_hetmoo_scap.variance_event import gaussian
from s_hetmoo_cov.coverage_dp import realized_utilities, solve_coverage_all_deletions as solve
from benchmarks.synthetic_suite import build_synthetic_suite
import numpy as np
from scipy.special import softmax
cases=[('HD-Nonlin-20',500,103,'A'),('HD-Spectral-30',500,100,'A'),
       ('HD-Spectral-30',500,100,'C'),('Homo-Null-20',800,104,'A'),
       ('HD-Skewed-20',500,100,'A'),('Microgrid-BESS-24',800,102,'A')]
name,B,seed,route=cases[int(sys.argv[2])]
grid=name=='Microgrid-BESS-24'
if grid:
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem,simulate_microgrid_day
    prob=MicrogridBESS24Problem()
else:
    prob=build_synthetic_suite()[name]
fin={}
old=runner.report
def capture(a,model,var,event):
    snap=old(a,model,var,event)
    if a.n.sum()==B:
        fin.update(a=a,model=model,var=var,event=event,snap=snap)
    return snap
runner.report=capture
out=runner.optimize(runner.BlackBoxProblem(prob),B,'SCAP-'+route,seed)
# Only after the final report is frozen.
a,model,var,event=fin['a'],fin['model'],fin['var'],fin['event']
f,p,sol=fin['snap']
idx=np.arange(len(a.n))
mu,sd=model.predict(a.u,idx)
_,pg=gaussian(prob.tau_e,prob.alpha,mu[:,2],sd[:,2],*var.quadrature(a.u,idx))
extra={}
if grid:
    F,viol,_=prob.evaluate_oos(a.x_int,n_oos=1000,seed=920000+seed)
    F=F/prob.hv_ref
    ok=viol<=prob.alpha+1.e-9
    # Post-trajectory, independent from policy and from its random streams.
    for i in sol.indices:
        g=np.random.default_rng([seed,7])
        values=np.array([simulate_microgrid_day(a.x_int[i],g,split='train')[2] for _ in range(2000)])
        extra[str(i)]=dict(n=int(a.n[i]),E=int(a.E[i]),p=p[i],mu=mu[i,2],sd=sd[i,2],train_rate=float((values>prob.tau_e).mean()),train_mu=values.mean(),train_sd=values.std(),oos=viol[i])
else:
    ok=prob.is_truly_feasible(a.x_int)
    F=prob.true_means(a.x_int)[:,:2]/prob.hv_ref
def metrics(i):
    v=realized_utilities(F[i],ok[i])
    return [float(v.u_cov),float(v.h_pos),float(1-ok[i].mean()) if len(i) else 1.]
m=metrics(sol.indices)
alt=metrics(solve(f,np.minimum(p,pg)).indices)
oracle=metrics(idx)[1]
w=16/(a.n+16)
gp=a.ybar[:,2]-model.d[:,2]*model.a[:,2]
sr=np.sqrt(w*sd[:,2]**2+(1-w)*model.d[:,2]+w*(1-w)*(gp-a.ybar[:,2])**2)
_,pnew=gaussian(prob.tau_e,prob.alpha,mu[:,2],sr,*var.quadrature(a.u,idx))
mix=metrics(solve(f,pnew).indices)
summary=json.loads(Path(sys.argv[1]).read_bytes())['cells'][f'{name}|B{B}']['methods']['SCAP-'+route]
unit=summary['hv_raw']/summary['hv_disp']/np.prod(prob.hv_ref)
target=summary['per_seed'][str(seed)]
match=bool(np.allclose([m[0],m[1]/unit,m[2]],[target['u_cov'],target['hv_disp'],target['cvr']],rtol=0,atol=1.e-8))
print(json.dumps(dict(problem=name,route=route,N=B,seed=seed,unique=len(a.n),matched=match,archive_HV=oracle/unit,report_HV=m[1]/unit,
                     U=m[0],cvr=m[2],fp=int(((p>=.75)&~ok).sum()),cap_fp=int(((np.minimum(p,pg)>=.75)&~ok).sum()),
                     capped_HV=alt[1]/unit,capped_U=alt[0],capped_CVR=alt[2],
                     b=event.beta.item(),wT=softmax(-event.loss)[1],splits=[len(t) for t in var.trees],
                     visits=int(sum(b['cost'] for b in out['actions'] if b['kind']=='repeat')),
                     units='physical' if grid else 'ratio',mixG_HV=mix[1]/unit,mixG_U=mix[0],mixG_CVR=mix[2],
                     oos_check=extra,paid_feasible=int(ok.sum()),p90=None if grid else float(np.percentile(abs(mu[:,2]-prob.true_means(a.x_int)[:,2])/sd[:,2],90)),seconds=out['wall_time_sec'])))
