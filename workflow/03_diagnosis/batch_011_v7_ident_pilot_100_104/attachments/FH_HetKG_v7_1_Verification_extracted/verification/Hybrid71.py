"""Local diagnostic, not a production build. Usage in README.md. Optional --dev-eval uses the pinned operational evaluation after the search, development only.
Constrained-filtration objective integration uses v7's own primitives. The pilot
does not modify the surrogate, protected sources or production runner.
"""
import os,sys,hashlib,json,platform
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
from collections import Counter
from dataclasses import replace
import numpy as np, scipy
from scipy.special import ndtr, owens_t
def setup(root):
    global a,o,r
    project=Path(root).resolve()/'s_hetmoo_2026'
    sys.path.insert(0,str(project))
    from s_hetmoo_v7 import allocation_v7 as a, optimizer_v7 as o, runner_v7 as r
    assert r.V7_SOURCE_SHA256=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'

use_entry=False
def hybrid(h,H,existing,openings,admitted,beta_risk=.25,allow_replication=True,force=False,
           scale=None,reserves=(),opening_data=None,site_keys=None,ref=(1.,1.)):
    beta=beta_risk
    data,front,pos,paid,indices,keys,omission=a._retain(h,H,existing,openings,np.asarray(admitted,int),
                        beta,allow_replication,force,scale,reserves,opening_data,site_keys)
    f,v,noise,prior,q,V,aux=data
    grid=a.COUNT_GRIDS[h]
    con=a.constraint_atoms(V,aux)
    tau=aux[:,5:6]
    high=a._safe_quantile(con,tau,2/3)
    low=a._safe_quantile(con,tau,1/3)
    left,right=a._safe_bins(con,tau,high)
    deep=con.log_safe+left
    bottom,middle=a._safe_bins(con,high,low)
    cb=np.stack((con.log_event,con.log_safe+right,deep+middle,deep+bottom),axis=-1)
    pi,P,log_P=a._posterior(grid,con.log_weights,cb,con.feasible[...,None])
    pi=pi[...,0]
    pi[:,0]=prior
    if use_entry:
        inds=np.flatnonzero((pi.max(1)<=1-beta)&np.isfinite(aux[:,9]))
        if len(inds):
            e=a._posterior_edge(con,tau,high,inds,beta,h)
            low[inds]=np.where(e<high[inds],e,low[inds])
            high[inds]=np.where((e>high[inds])&(e<tau[inds]),e,high[inds])
            left,right=a._safe_bins(con,tau,high)
            deep=con.log_safe+left
            bottom,middle=a._safe_bins(con,high,low)
            cb=np.stack((con.log_event,con.log_safe+right,deep+middle,deep+bottom),axis=-1)
            pi,P,log_P=a._posterior(grid,con.log_weights,cb,con.feasible[...,None])
            pi=pi[...,0];pi[:,0]=prior
    raw=lambda z:aux[:,7]+aux[:,8]*z[:,0]
    partitions=tuple(a.PartitionSpec(x,y,'constraint',ref,front,z) for x,y,z in zip(aux[:,11],raw(low),raw(high)))
    sd=a._sd(v,noise,np.arange(1,h+1))
    area0=a._improvement(f[:,0],f[:,1],front,pos)
    area=a._area(f,sd,front,pos)
    log_area=a._log(area) if len(front) else a._log_positive_part(1.-f[:,None],sd).sum(-1)
    area=np.column_stack((area0,area))
    log_area=np.column_stack((a._log(area0),log_area))
    fac=np.maximum(pi-(1-beta),0.)/beta
    log_L=log_area[:,grid.t]+a._log(fac)
    shift=log_L.max()
    shift=float(shift) if np.isfinite(shift) and shift < -27. else 0.
    L=np.exp(log_L-shift) if shift else area[:,grid.t]*fac
    L0=np.where(paid,L[:,0],0.)
    G,log_G=a._forward(grid,P,L,L0,log_P,log_L)
    log_G[L0>0]+=shift
    t=a.FiniteTables(grid,P,L,L0,G,log_G,shift,partitions,indices,keys,
                      float(omission),log_L,log_P,pi,np.broadcast_to(f[:,None],(*L.shape,2)))
    t.detail=(f,sd,front,pos,fac,np.array(ref),area)
    return t

def summarize_table(t):
    return dict(menu=len(t.G),kinds=dict(Counter(z.kind for z in t.partitions)),
                posG=int((t.G[:,1:]>0).any(1).sum()),finite_log=int(np.isfinite(t.log_G).any(1).sum()),
                highpi=int((t.pi[:,0]>=.75).sum()),reaches=int((t.pi>.75).any(1).sum()),
                max_log=float(t.log_G.max()) if np.isfinite(t.log_G).any() else None)
def sign_parts(gap,s,first):
    # Return E[(gap-sZ)+ | first reading residual <=0] and its complement.
    # Independent coordinates. Equal branches when the predictive law is degenerate.
    gap,s,first=np.broadcast_arrays(gap,s,first)
    d=np.divide(gap,s,out=np.zeros_like(s),where=s>0.)
    r=np.minimum(np.divide(first,s,out=np.zeros_like(s),where=s>0.),1.)
    e=np.sqrt((1-r)*(1+r)); reg=e>0.
    k=np.divide(r,e,out=np.zeros_like(r),where=reg)
    p=ndtr(d)/2+owens_t(d,k)
    phi0=1/np.sqrt(2*np.pi)
    phi=lambda x:phi0*np.exp(-.5*x*x)
    m=phi(d)*ndtr(-k*d)+r*phi0*ndtr(np.divide(d,e,out=np.zeros_like(s),where=reg))
    p=np.where(reg,p,ndtr(np.minimum(0,d)))
    m=np.where(reg,m,phi(np.minimum(0,d)))
    A=a._positive_part(gap,s)
    lo=np.where(s>0,2*(gap*p+s*m),A)
    # Numerical protection at roundoff. Check averages against the unsplit table.
    lo=np.clip(lo,0.,2*A)
    return np.stack((lo,2*A-lo))
def sign_areas(t):
    f,sd,front,pos,fac,ref,area=t.detail
    n,b=sd.shape[:2]
    def widths(gap,dim):
        return sign_parts(gap[:,None],sd[:,:,dim,None],sd[:,:1,dim,None])
    X=np.r_[front[:,0],1.];Y=np.r_[1.,front[:,1]]
    wx=widths(X-f[:,0,None],0)
    wx[...,1:]=np.diff(wx,axis=-1)
    wy=widths(Y-f[:,1,None],1)
    B=np.einsum('ajtk,bjtk->abjt',np.maximum(wx,0),wy)
    i=np.flatnonzero(pos>=0)
    if len(i):
        def selfwidth(dim,edge):
            d=sd[i,:,dim]
            gap=(edge-f[i,dim])[:,None]
            return np.maximum(0,sign_parts(gap,d,d[:,:1])-sign_parts(0.*gap,d,d[:,:1]))
        B[:,:,i,:]+=np.einsum('ajt,bjt->abjt',selfwidth(0,X[pos[i]+1]),selfwidth(1,Y[pos[i]]))
    assert np.max(abs(B.mean((0,1))-area[:,1:]))<1e-10
    return B.reshape(4,n,b)
class SignBin:
    def __init__(self,part,f,ref):
        self.part=part;self.f=f;self.ref=ref;self.node=None
    def bin(self,y):
        if self.node is None:
            idx=(np.asarray(y[:2])/self.ref>self.f)
            self.node=2*int(idx[0])+int(idx[1])
            self.mask[:]=self.masks[self.node]
        return self.part.bin(y)
def joint_plan(t,H,mode):
    # Same static curves, four independent first-reading sign branches.
    if mode!='stopping':raise ValueError(mode)
    if t.log_shift!=0 or np.any(np.isfinite(t.log_G)&(t.G==0.)):
        global reserves_fallback
        reserves_fallback+=1
        return a.stopping_plan(t,H,mode)
    F,blocks,minus,upper,log_minus=a._portfolio_data(t,H)
    f,sd,front,pos,fac,ref,area=t.detail
    qs=[];ubs=[];stops=[]
    for cond in sign_areas(t):
        x=np.column_stack((area[:,0],cond))[:,t.grid.t]
        L=x*fac
        u=replace(t,L=L,log_L=a._log(L),log_shift=0.)
        q,ub,mask,log_q=a.stopping_values(u,H,minus,upper,None)
        qs.append(q);ubs.append(ub);stops.append(mask)
    q=np.mean(qs,axis=0)
    val=float(q.max())
    if val<=0 or not np.isfinite(val) or val<F-1e-10:
        return a.stopping_plan(t,H,mode)
    j=int(q.argmax())
    rule=SignBin(t.partitions[j],f[j],ref)
    rule.mask=stops[0][j].copy();rule.masks=np.stack(stops)[:,j,:]
    hi=float(np.mean(ubs,axis=0)[j])
    return a.StoppingPlan(j,rule,rule.mask,val,F,hi,max(0.,hi-val),t.omission_bound,blocks,
                    float((upper[j]-minus[j]).max()),float(np.log(val)),int(blocks[j]))


reserves_fallback=0
def run(root,case,seed,B,arm,evaluate=False):
    setup(root)
    assert seed in range(100,105) and B in (180,300,500,800)
    assert arm in ('control','control2','gauss','hybrid','hybrid2','joint','static','hybridG')
    name={'RZ':'Het-RZDT2','ED':'ED-Staff-24','MG':'Microgrid-BESS-24','HN':'Homo-Null-20',
          'SK':'HD-Skewed-20','SP':'HD-Spectral-30'}[case]
    p=r._build_problem(name)
    baseline=arm in ('control','control2','gauss')
    original=o.build_tables
    plan=o.stopping_plan
    first={}
    def build(*args,**kwargs):
        if not first:
            old=original(*args,**kwargs)
            new=hybrid(*args,**kwargs)
            assert old.indices==new.indices
            first.update(v7=summarize_table(old),hybrid=summarize_table(new))
            return old if baseline else new
        return (original if baseline else hybrid)(*args,**kwargs)
    o.build_tables=build
    if arm=='joint':o.stopping_plan=joint_plan
    config=o.FHHetKGConfig(total_budget=B,horizon_mode='two_job' if arm.endswith('2') else 'single_job',
                           use_tail_gp=arm not in ('gauss','hybridG'),alloc_mode='commit' if arm=='static' else 'stopping')
    try:out=o.FHHetKGOptimizer(p,config).run(seed)
    finally:o.build_tables=original;o.stopping_plan=plan
    jobs=out.extra['per_decision']
    counts=Counter()
    for j in jobs:counts[tuple(j['x'])]+=j['delivered']
    result=dict(rare_standard_fallback=reserves_fallback,case=case,arm=arm,seed=seed,B=B,t0=out.n_init_evals,first=first,nrep=out.n_seq_replicate,
            unique=out.n_unique_designs,max_calls=max(counts.values()),nrec=len(out.recommended_x),
            events=len(jobs),timing=out.wall_time_sec,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
            **{k:out.extra[k] for k in ('n_admitted','first_eligible_step','lambda_final','prequential_D_tail',
              'support_failure_count','rebuild_interrupt_count','delivered_block_hist','wall_breakdown')})
    result['path_sha']=hashlib.sha256(json.dumps([(j['x'],j['delivered']) for j in jobs]).encode()).hexdigest()
    if case in ('RZ','HN','SK','SP'):
        result['synthetic']=r.frozen._synthetic_metrics(p,[out.recommended_x],
                                  lambda x:out.tail_model.predict_chance(p.normalize(x))[-1])[0]
    if case=='RZ':
        result['left_calls']=sum(n for x,n in counts.items() if x[0]<=4)
    if evaluate and case in ('MG','ED'):
        # The search is complete before access to the frozen dev scenarios.
        assert B in (300,800) and seed in range(100,105)
        ev=r.frozen._oos_metrics(p,[np.unique(out.recommended_x,axis=0)],1000,r.OOS_OFFSETS[name]+seed)[0]
        result['operational']={k:ev[k] for k in ['oos_evals','oos_hv_strict','oos_cvr_strict','u_beta']}
        result['operational']['certified_u']=ev['u_beta'] if out.n_admitted else 0.
    return result
if __name__=='__main__':
    root,case,seed,B,arm=sys.argv[1:6]
    print(json.dumps(run(root,case,int(seed),int(B),arm,"--dev-eval" in sys.argv[6:]),allow_nan=False))

