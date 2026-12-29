"""Uncertified speed and activation test. Never writes to the checkout.
SingleH + 1B + targeted 4-bin split + centered linear comparisons + score shrinkage.
Only proposal ranking uses approximate tails. Paid rows and all retained rows
get v7 admission. The kernel, P1-E and P1-A are unmodified. Optional --dev-eval after search.
"""
import Hybrid71 as z
import sys,os,json
import numpy as np
from scipy.special import log_ndtr,ndtri_exp
root,case,ss,bs=sys.argv[1:5]
seed,B=int(ss),int(bs)
assert case in ['RZ','ED','MG'] and seed in range(100,105) and B in (300,800)
z.setup(root)
o,a=z.o,z.a
from s_hetmoo_v7 import surrogate_v7 as gp
from dataclasses import replace
orig=gp.ConstraintModel.prequential_score_step
def pre(self,x,y,i=None):
    out=orig(self,x,y,i)
    j=len(self.gauss_states)
    def f(lam):return gp.predictive_cdf(self.tilt_state,self.before[j],self.grid,self.threshold,self.za,lam)
    n=f(0.); d=self.grid[1]*(f(1.)-n)
    self.nullvar=getattr(self,'nullvar',0.)+float(d@(np.minimum.outer(n,n)-np.outer(n,n))@d)
    return out
def choose(self):
    A,B,V=self.num,self.den,getattr(self,'nullvar',0.)
    if B<=0 or A<=0 or A*A<=V:return 0.
    s=1-V/(A*A)
    x=min(1.,s*A/B)
    C=self.D_tail-2*A+B
    return x if C+x*(2*A-x*B/s)>0 else 0.
gp.ConstraintModel.prequential_score_step=pre
gp.ConstraintModel._choose_lambda=choose

# Fast proposal order only. First-order Gaussian probability of a location
# below the plug-in chance boundary. Do not claim exhaustive menu optimality.
oldpred=o.predict_menu
def proposals(models,ref,U=None):
    if U is None:return oldpred(models,ref,U)
    f,v,n=[np.column_stack(c) for c in zip(*(m.predict(U) for m in models[:2]))]
    t=models[2];mu,h,V=t._local(U)[:3]
    st=t.active_state
    b=t.za if st.lam==0. else float(gp.conditional_boundary(*st.theta,st.lam,t.za))
    sd=np.exp(.5*gp.link(h))
    u=.5*sd*b*gp.link_deriv(h)
    var=np.maximum(0.,V[:,0,0]+u*u*V[:,1,1]-2*u*V[:,0,1])
    q=(t.threshold+sd*b-mu)/np.sqrt(np.maximum(var,1e-300))
    aux=np.zeros((len(mu),12))
    return f/ref,v/ref**2,n/ref**2,np.exp(log_ndtr(q)),q,V,aux
orig_open=o._openings
def fast_open(*args,**kwargs):
    p,cfg,models,existing,admitted,X,axes,index,ref,h,scale,rng=args
    o.predict_menu=proposals
    try:pool,_,screen,res,source=orig_open(*args,**kwargs)
    finally:o.predict_menu=oldpred
    if len(pool)==0:return pool,None,None,(),source
    # Include the best h+2 for each duration and all protected reserves.
    selected=np.unique(np.r_[res,np.argsort(-screen[0],axis=0,kind='stable')[:h+2].ravel()])
    pool=pool[selected]
    exact=oldpred(models,ref,p.normalize(pool))
    curves=a.opening_curves(exact,existing[0][admitted],h,cfg.beta_risk,cfg.alloc_mode,
                             cfg.allow_replication,scale,log_empty=True)
    # Charge the entire retained proposal set to the exact local DP.
    return pool,exact,curves,np.arange(len(pool)),[source[j] for j in selected]
if '--full-screen' not in sys.argv[5:]: o._openings=fast_open
# Insert the entry re-split using the frozen prior and v7 edge search.
z.use_entry=True

oldstop=a.stopping_values
def centered(t,H,outside,upper,log_outside=None):
    g=t.grid
    def solve(curve):
        W=t.L.copy();stop=np.ones_like(W,dtype=bool)
        for layer in g.layers[-2:0:-1]:
            k=H-g.t[layer[0]]
            delta=(curve[:,k]-curve[:,k-1])[:,None]
            v=(t.P[:,layer]*W[:,g.CHILD[layer]]).sum(2)-delta
            stop[:,layer]=v<=W[:,layer]
            W[:,layer]=np.maximum(v,W[:,layer])
        q=(t.P[:,0]*W[:,g.CHILD[0]]).sum(1)-t.L0+curve[:,H-1]
        return q,stop
    q,s=solve(outside);ub,_=solve(upper)
    lq=a._log(q)+t.log_shift
    if log_outside is not None:
        # Preserve the original v7 log rescue for extreme zero-baseline rows.
        _,_,s0,l0=oldstop(t,H,outside,upper,log_outside)
        idx=t.L0==0.
        lq[idx]=l0[idx];s[idx]=s0[idx]
    return q,ub,s,lq
a.stopping_values=centered
ans=z.run(root,case,seed,B,'hybrid','--dev-eval' in sys.argv[5:])
ans['arm']='full_screen' if '--full-screen' in sys.argv[5:] else 'smoke'
print(json.dumps(ans,allow_nan=False))

