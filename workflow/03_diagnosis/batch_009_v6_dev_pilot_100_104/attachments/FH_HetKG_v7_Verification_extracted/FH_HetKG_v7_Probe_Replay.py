"""Passive v6 first-draw audit, checkout 5865618. Run from the command line.
python -B FH_HetKG_v7_Probe_Replay.py /path/to/repo RZ 100 farthest 300
Arguments after the root: RZ/MG/ED, dev seed, farthest/opt_var, budget.
No operational OOS draws. Alternate durations never enter optimizer decisions.
Optional --eight separates the two terms in the incremental value of seven more calls.
Optional --path adds a retrospective synthetic coverage audit and probe margins.
Optional --deep adds a continuous probe bound and a 40-node terminal sensitivity comparison.
"""
import os,sys,json,hashlib,platform
from pathlib import Path
sys.dont_write_bytecode=True
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
import numpy as np,scipy
from scipy.special import ndtr
from threadpoolctl import threadpool_info
from dataclasses import replace
if not __debug__:raise ValueError("Enable assertions")
root=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
case,seed,anchor,B=sys.argv[2:6]
deep="--deep" in sys.argv[6:]
path_diag="--path" in sys.argv[6:]
paths=[]
cont=[]
eights=[]
inspect8="--eight" in sys.argv[6:]
seed,B=int(seed),int(B)
if seed not in range(100,105) or B not in (300,500,800):raise ValueError('Development only')
m=json.loads((root/'cluster/fh_hetkg_v6_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
f={str(k.relative_to(root)):hashlib.sha256(k.read_bytes()).hexdigest() for k in (root/'s_hetmoo_v6').glob('*.py')}
assert hashlib.sha256(json.dumps(f,sort_keys=True,separators=(',',':')).encode()).hexdigest()==m['v6_source_sha256']=='7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018'
for key in ('s_hetmoo_v3/fh_chv_kg.py','benchmarks/synthetic_suite.py','phase0_tan_errata/problems.py',
            'engineering_cases/ed_staffing_24.py','engineering_cases/microgrid_bess_24.py','data/caiso_2024/caiso_2024_hourly_sp15.csv'):
    assert hashlib.sha256((root/key).read_bytes()).hexdigest()==m[key]
sys.path.insert(0,str(root))
from s_hetmoo_v6 import optimizer_v6 as o,allocation_v6 as a
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from phase0_tan_errata.problems import pareto_nondominated_mask
p={'RZ':lambda:build_synthetic_suite()['Het-RZDT2'],'MG':MicrogridBESS24Problem,'ED':EDStaffing24Problem}[case]()
orig_open,orig_plan,orig_res=o._openings,o.whole_block_plan,o.resolve_probe_continuation
pending={}
rows=[]
upper_checks=[]
def observe_open(*args,**kwargs):
    pending['empty']=not len(args[4])
    pending['model']=args[2][2]
    if path_diag and case=='RZ':
        X=args[5]
        ids=np.flatnonzero(X[:,0]<=4)
        # Retain observed points and selected indices. No truth accessed here.
        paths.append((X[ids].copy(),args[3][3][ids].copy(),args[3][0][ids].copy(),np.isin(ids,args[4])))
    return orig_open(*args,**kwargs)
def observe_plan(*args,**kwargs):
    plan=orig_plan(*args,**kwargs)
    pending['x']=kwargs['site_keys'][int(plan.kind=='open')][plan.index].copy()
    return plan
def observe_res(plan,z):
    chosen=orig_res(plan,z)
    state=plan.j_state
    # The newly assimilated state is available before the next scheduled rebuild.
    if deep and plan.log_shift==0 and plan.F_static>0.:
        sd=state.v/np.sqrt(np.maximum(state.v+state.noise/plan.reserved_h,1e-300))
        area=a._area(state.f[None],sd[None,None],state.front_minus_j)[0,0]
        last=float(area*np.exp(a.log_option_value(state.q,state.rho[-1],state.beta))-state.L0)
        ub=last+plan.F_minus_j[-2]
        # Subtracting an incumbent baseline can introduce ~1e-16 absolute error.
        upper_checks.append((plan.Q_value,ub,plan.F_static,pending['x'][0]))
    pi,q=pending['model'].predict_chance(p.normalize(pending['x']))[:2]
    r=state.rho[0]
    proxy=ndtr((state.q+r*z[2])/np.sqrt(1-r*r)) if r*r<1.-1e-14 else float(state.q+z[2]>=0)
    # Replace just the first posterior admission. Keep the same outside DP and
    # conditional remaining resolution. This is a diagnostic, not a v7 rollout.
    if r*r<1.-1e-14:
        trial=replace(plan,j_state=replace(state,q=q.item()*np.sqrt(1-r*r)-r*z[2]))
        alt=orig_res(trial,z).block
    else:alt=-1
    if path_diag:
        if plan.log_shift==0 and chosen.log_shift==0:
            outside=plan.F_minus_j[-2::-1]
            cont.append((chosen.block,plan.static_block,int(plan.kind=='open'),len(plan.funded_jobs),
                         float(chosen.gains[-1]-chosen.gains[0]),float(outside[0]),float(plan.F_static),
                         *map(float,z),float(r),ndtr(state.q),float(pi.item())))
    if inspect8 and chosen.block==8:
        loc,sdev,L=a._conditional_terms(state,z[:2][None],z[2:])
        if len(state.front_minus_j):
            A=a._area(loc,sdev[None],state.front_minus_j)[0]
            with np.errstate(divide="ignore"): la=np.log(A)
        else:la=a._log_positive_part(1.-loc[:,None],sdev[None]).sum(-1)[0]
        # Shapley decomposition of A8 M8 - A1 M1, in relative units
        x=np.exp(la[0]-la[-1]) if np.isfinite(la[-1]) else np.nan
        y=np.exp(L[0,0]-L[0,-1]) if np.isfinite(L[0,-1]) else np.nan
        share=.5*(1-x)*(1+y)/(1-x*y) if x*y<1 else np.nan
        eights.append((int(plan.kind=='open'),int(pending['empty']),int(len(plan.funded_jobs)==1),plan.static_block,
                       not np.isfinite(la[0]),not np.isfinite(L[0,0]),share,float(pi.item()),float(state.rho[0])))
    rows.append((proxy,pi.item(),ndtr(state.q),chosen.block,alt,plan.static_block,
                 pending['x'][0],plan.kind=='open',r,z[2],pending['model'].active_tail))
    return chosen
o._openings,o.whole_block_plan,o.resolve_probe_continuation=observe_open,observe_plan,observe_res
cfg=o.FHHetKGConfig(total_budget=B,anchor_mode=anchor)
try: run=o.FHHetKGOptimizer(p,cfg).run(seed)
finally:o._openings,o.whole_block_plan,o.resolve_probe_continuation=orig_open,orig_plan,orig_res
extra=run.extra
jobs=extra['per_decision']
assert len(rows)==sum(j['z_obs'] is not None for j in jobs)
arr=np.array(rows)
def summary(a):
    if not len(a):return dict(n=0)
    pr,obs,base,b,alt,stat,x,fresh,r,z,t=a.T
    valid=alt>=1
    count=lambda idx:int(np.sum(idx))
    out=dict(n=len(a),n_valid=count(valid),pi_MAE=float(abs(pr-obs).mean()),pi_bias=float((pr-obs).mean()),
       threshold_disagreement=count((pr>=.75)!=(obs>=.75)),
       static_gt1=count(stat>1),shrunk_to_one=count((stat>1)&(b==1)),to_one=count(b==1),to_eight=count(b==8),
       stop_to_continue=count((b==1)&(alt>1)),continue_to_stop=count((b>1)&(alt==1)),
       eight_to_one=count((b==8)&(alt==1)),one_to_eight=count((b==1)&(alt==8)),
       changed=count(valid&(b!=alt)),tilt=count(t),static_total=int(stat.sum()),
       paid=int(b[valid].sum()),substitution_total=int(alt[valid].sum()))
    return out
out=dict(case=case,seed=seed,anchor=anchor,budget=B,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
         blas=[v.get('version') for v in threadpool_info() if v['user_api']=='blas'],
         nrep=B-run.n_unique_designs,eli=extra['n_eligible'],fe=extra['first_eligible_step'],
         n8=sum(j['delivered']==8 for j in jobs),n8_open=sum(j['delivered']==8 and j['kind']=='open' for j in jobs),
         nrec=len(run.recommended_x),Dvar=extra['prequential_D_var3'],Dtail=extra['prequential_D_tail'],
         all_probes=summary(arr),opening_probes=summary(arr[arr[:,7]>0]),incumbent_probes=summary(arr[arr[:,7]==0]),
         history_sha=hashlib.sha256(json.dumps([(j['step'],j['x'],j['delivered']) for j in jobs]).encode()).hexdigest())
if deep:
    from scipy.special import roots_hermitenorm
    from s_hetmoo_v6 import surrogate_v6 as gp
    model=run.tail_model
    # Raw local posterior probabilities before the empirical safeguard.
    initial=model.predict_chance()[0]
    old=gp.GH,gp.GW
    n40,w40=roots_hermitenorm(40)
    try:
        gp.GH,gp.GW=n40,w40/w40.sum()
        refined=model.predict_chance()[0]
    finally:gp.GH,gp.GW=old
    idx=np.array([model.index[u.tobytes()] for u in p.normalize(run.recommended_x)])
    uq,ub,static,level=np.array(upper_checks).T
    bad=uq>ub+1.e-12+1.e-8*np.abs(ub)
    out['sensitivity']=dict(ordinary_probes=len(ub),above_upper=int(bad.sum()),maximum_excess=float(np.maximum(uq-ub,0.).max()),
        terminal_pi_all=int(len(initial)),terminal_crossings=int(((initial>=.75)!=(refined>=.75)).sum()),
        returned_crossings=int(((initial[idx]>=.75)!=(refined[idx]>=.75)).sum()),
        returned_max_abs=float(abs(initial[idx]-refined[idx]).max()),all_max_abs=float(abs(initial-refined).max()))
if case=='RZ':
    x=run.recommended_x
    y=p.true_means(x)[:,:2]
    good=p.is_truly_feasible(x)&(y<p.hv_ref).all(1)
    z=x[good,0][pareto_nondominated_mask(y[good])]
    L=[j for j in jobs if j['x'][0]<=4]
    out.update(left_probes=summary(arr[arr[:,6]<=4]),right_probes=summary(arr[arr[:,6]>=78]),
               left_jobs=len(L),left_draws=sum(j['delivered'] for j in L),
               left_nd=int((z<=4).sum()),right_nd=int((z>=78).sum()),
               first_left_admit=min([i for i in extra['first_by_level']['admitted'][:5] if i]+[B+1]))
if path_diag:
    sample=np.array(cont)
    rngs={}
    for k,mask in [('open8',(sample[:,0]==8)&(sample[:,2]==1)),('rep8',(sample[:,0]==8)&(sample[:,2]==0)),('open1',(sample[:,0]==1)&(sample[:,2]==1))]:
        t=sample[mask]
        if not len(t):continue
        rngs[k]=dict(n=len(t),static8=int((t[:,1]==8).sum()),only_one_funded=int((t[:,3]==1).sum()),
                    median_share_cost_of_last_seven=float(np.median(t[:,5]/np.maximum(abs(t[:,4]),1e-200))),
                    median_predicted_rho1=float(np.median(t[:,10])),median_initial_pi=float(np.median(t[:,11])),
                    median_actual_pi=float(np.median(t[:,12])),median_favorable_z=float(np.median(t[:,9])),
                    median_objective_z=np.median(t[:,7:9],axis=0).tolist())
    out['ordinary_groups']=rngs
    if case=='RZ':
        pathsummar=[]
        for X,prob,f,admit in paths:
            ok=p.is_truly_feasible(X)
            good=ok&(p.true_means(X)[:,:2]<p.hv_ref).all(1)
            in_box=(f<1).all(1)
            elig=in_box&(prob>=.75)
            pathsummar.append([len(X),int(admit.sum()),int(good.sum()),int((good&in_box).sum()),int((good&elig).sum()),
                int((good&admit).sum()),float(prob[good].max(initial=0.))])
        A=np.array(pathsummar)
        out['left_review_columns']=['unique_level0to4','admitted','true_feasible_in_physical_box','also_predicted_in_box','also_eligible','also_admitted','max_pi_true_in_box']
        out['left_first_review']=pathsummar[0]
        out['left_last_review']=pathsummar[-1]
        out['left_ever_positive_reviews']=(A>0).sum(axis=0).tolist()
        out['left_reviews']=len(paths)
        out['left_review_maxima']=A.max(axis=0).tolist()
        out['left_first_review_with_true_in_box']=int(np.argmax(A[:,2]>0)+1) if A[:,2].any() else None
if inspect8 and eights:
    mat=np.array(eights)
    res={}
    for label,idx in [('open',mat[:,0]==1),('repeat',mat[:,0]==0),('all',mat[:,0]>=0)]:
        if not idx.any():continue
        q=mat[idx]
        fin=q[np.isfinite(q[:,6]),6]
        res[label]=dict(n=len(q),empty=int(q[:,1].sum()),solo_funded=int(q[:,2].sum()),static8=int((q[:,3]==8).sum()),
                        zero_area_after_first=int(q[:,4].sum()),zero_option_after_first=int(q[:,5].sum()),
                        share_computable=len(fin),mean_objective_share=float(fin.mean()) if len(fin) else None,
                        median_pi_actual=float(np.median(q[:,7])),median_rho1=float(np.median(q[:,8])))
    out['eight_draw_jobs']=res
print(json.dumps(out,allow_nan=False))
