"""Replay a first action difference with the batch 024 harness. No benchmark truth.
Use at c41900a root. python -W error SCAP_R3_2_Forks.py CASE SEED SCOPE|SCALE|F2
Cases as in run_exp_b.py. Outputs one JSON object. This is a diagnostic, not a solver.
"""
import sys, os, json, hashlib
from copy import deepcopy,copy
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
sys.path.insert(0,str(Path.cwd()/'workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation'))
import run_exp_b as B
np=B.np
j,seed,contrast=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
if seed not in B.SEEDS or j not in range(6): raise ValueError('development only')
lhs,rhs={'SCOPE':('O1_exact','O2_exact'),'SCALE':('O2_exact','O2_all_slate'),
         'F2':('O2_all_slate','O2_all_slate')}[contrast]
name,budget=B.CELLS[j]
if j in B.BANKS:
    factory,det,_=B.BANKS[j]
    prob=factory()
else:
    prob,det=B.build_synthetic_suite()[name],None
class Fork(Exception): pass
out=dict(case=j,seed=seed,contrast=contrast,problem=name,count=0,found=False)
def capture(l):
    H,rng,raw,p=l['H'],l['rng'],l['opt'],l['prob_f']
    a=l['a']
    f,paid,m=raw.f,raw.paid,raw.m
    sd=np.sqrt(raw.K.diagonal().clip(0))
    z=raw.g/np.where(sd>0,sd,1.)
    check=l['self'].step % l['self'].interval==0
    inc=B.acq.solve(f[paid],p[paid]).value if check else None
    def choose(var,old):
        area=B.areas(f,p,paid,var)
        plan=copy(raw)
        plan.w=B.weights(area,sd,z,var)
        if var==lhs: assert np.array_equal(plan.w,raw.w)
        # Only the first action is used. Still evaluate the full funded horizon.
        acts,gap=plan.greedy(H)
        q=acts[0]
        gains,flip=[],False
        if check:
            compare=B.acq.Plan.compare if old else type(plan).compare
            acts,gains,flip=compare(plan,acts,deepcopy(rng),inc)
        h=acts[0]
        def action(q):
            k=q%m
            return ('paid' if paid[k] else 'fresh')+'-'+str(1+q//m)+'@'+str(k)
        return plan,dict(variant=var,paid_area=area[paid].sum(),new_area=area[~paid].sum(),
            funded=action(q),executed=action(h),kg=gains,flip=flip,pre_gap=gap),q,h
    left,L,fl,el=choose(lhs,False)
    right,R,fr,er=choose(rhs,contrast=='F2')
    out['count']+=1
    if el==er:return
    def parts(opt,h):
        k=h%m
        cost=1+h//m
        M,V,_=opt.state([h])
        post=np.sqrt(np.maximum(0,M.diagonal()+opt.t**2*V.diagonal()))
        term=opt.w*(sd-post)/cost
        disc=(opt.mass@opt.cover[:,k])/cost
        gain=term.sum()+disc
        assert abs(gain-(opt.value([])-opt.value([h]))/cost)<1e-10
        return dict(paid_risk=term[paid].sum(),new_risk=term[~paid].sum(),
                    discovery=disc,gain=gain,p=p[k],index=int(k))
    for info,obj in [(L,left),(R,right)]:
        info['funded_L']=parts(obj,fl)
        info['funded_R']=parts(obj,fr)
    # Diagnostic pricing on the identical frozen paid *slate*. No follow-up action is changed.
    base=B.acq.solve(f[paid],p[paid]).value
    def value_at(q):
        k=q%m
        idx=np.r_[np.flatnonzero(paid & (np.arange(m)!=k)), k]
        def W(z):
            return B.acq.solve(f[idx],np.r_[p[idx[:-1]], z]).value
        now,win,lose=W(p[k]),W(1.),W(0.)
        access,learn=now-base,p[k]*win+(1-p[k])*lose-now
        assert min(access,learn)>=-1e-10
        return dict(p=float(p[k]),access=access,information=learn,total=access+learn)
    for info,fund,act in [(L,fl,el),(R,fr,er)]:
        info['reveal_funded']=value_at(fund)
        info['reveal_executed']=value_at(act)
    out.update(found=True,t=int(a.n.sum()),kg_step=check,old_count=int(paid.sum()),m=m,
               left=L,right=R,first_design_L=l['X'][el%m].tolist(),first_design_R=l['X'][er%m].tolist(),
               state_sha256=hashlib.sha256(b''.join(x.tobytes() for x in (l['X'],p,raw.M,raw.L,raw.g))).hexdigest())
    raise Fork
r,_=B.configure('CombinedAdaptive',lhs,capture)
try:
    r['optimize'](B.runner.BlackBoxProblem(prob,det),budget,'SCAP-C',seed)
except Fork: pass
print(json.dumps(out,allow_nan=False,default=lambda x:x.item()))
