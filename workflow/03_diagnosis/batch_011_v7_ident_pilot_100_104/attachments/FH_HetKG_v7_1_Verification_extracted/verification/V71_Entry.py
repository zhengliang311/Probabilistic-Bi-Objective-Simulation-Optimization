"""Dev-only first decision comparison on the same H=16 menus.
Reprice every count state, replacing a tercile by a predictive entry split only
for rows with zero accessible chance option. No held-out outcomes, no rollout.
"""
import sys,json
import numpy as np
import Hybrid71 as z
z.setup(sys.argv[1])
a,o,r=z.a,z.o,z.r
class Finish(Exception): pass
def refine(*args):
    t=a.build_tables(*args); u=z.hybrid(*args)
    h,H,existing,openings,admitted,beta,allow,force,scale,res,curves,keys,ref=args
    data,FR,pos,paid,ids,_,_=a._retain(h,H,existing,openings,admitted,beta,allow,force,scale,res,curves,keys)
    assert t.indices==u.indices==ids
    f,v,noise,p0,q,V,aux=data
    f,sd,FR,pos,fac,ref,area=u.detail
    con=a.constraint_atoms(V,aux)
    tau=aux[:,5:6]
    high=a._safe_quantile(con,tau,2/3)
    low=a._safe_quantile(con,tau,1/3)
    missing=(u.pi.max(1)<=1-beta)&np.isfinite(aux[:,9])
    idx=np.flatnonzero(missing)
    if len(idx):
        edge=a._posterior_edge(con,tau,high,idx,beta,h)
        lo0,hi0=low[idx],high[idx]
        # Preserve the rare event as a union of bins. Keep a second interior
        # cutoff while avoiding an empty bin at tau or a repeated cutoff.
        low[idx]=np.where(edge<hi0,edge,lo0)
        high[idx]=np.where((edge>hi0)&(edge<tau[idx]),edge,hi0)
    assert np.all(low<high) and np.all(high<tau)
    left,right=a._safe_bins(con,tau,high)
    deep=con.log_safe+left
    bottom,middle=a._safe_bins(con,high,low)
    cb=np.stack((con.log_event,con.log_safe+right,deep+middle,deep+bottom),axis=-1)
    g=u.grid
    pi,P,logP=a._posterior(g,con.log_weights,cb,con.feasible[...,None])
    pi=pi[...,0];pi[:,0]=p0
    assert np.max(abs(np.exp(cb).sum(2)-1))<1e-10
    factor=np.maximum(0,pi-(1-beta))/beta
    logL=a._log(factor)+a._log(area)[:,g.t]
    if not len(FR):
        logL[:,1:]=a._log(factor[:,1:])+a._log_positive_part(1.-f[:,None],sd).sum(-1)[:,g.t[1:]-1]
    L=area[:,g.t]*factor
    G,lg=a._forward(g,P,L,np.where(paid,L[:,0],0.),logP,logL)
    old,base,fix=[np.isfinite(x).any(1) for x in (t.log_G,u.log_G,lg)]
    assert not np.any(base&~fix)
    result.append(dict(case=code,seed=seed,menu=len(p0),v7=int(old.sum()),terciles=int(base.sum()),
               targeted=int(fix.sum()),attempt=int(len(idx)),old_still_lost=int((old&~fix).sum()),
               max_log_G=float(lg.max()) if fix.any() else None))
    raise Finish()
o.build_tables=refine
result=[]
for code in ['Het-RZDT2','ED-Staff-24','Microgrid-BESS-24','Homo-Null-20']:
    p=r._build_problem(code)
    for seed in range(100,105):
        B=500 if code=='Homo-Null-20' else 300
        try:o.FHHetKGOptimizer(p,o.FHHetKGConfig(total_budget=B)).run(seed)
        except Finish:pass
print(json.dumps(result,indent=2,allow_nan=False))

