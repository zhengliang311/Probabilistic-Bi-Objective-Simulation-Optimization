"""Rerun only dev RZDT2. Observers never provide truth to the optimizer."""
import json,sys
from pathlib import Path
from Replay25 import A,C,D
from scipy.special import softmax,ndtr
import numpy as np
def trace(seed):
    assert 100 <= seed <= 104
    prob = C.B.build_synthetic_suite()[C.CELLS[1][0]]
    r = A.configure_64(A.ARM)
    plan = r["Policy"].choose.__globals__["Plan"]
    comp, report = plan.compare, r['report']
    states, last = [], {}
    def end(a,model,var,event):
        out = report(a,model,var,event)
        last.update(a=a,model=model,var=var,event=event,snap=out)
        return out
    def menu(self,seq,rng,base,X,H):
        a=last["a"]
        m=self.m
        choice,s,flip=comp(self,seq,rng,base,X,H)
        flags=prob.normalize(X)[:,0]<.5
        actions={seq[0]}
        for off,gains in self.nominees:
            for paid in (True,False):
                group=np.flatnonzero(self.paid==paid)
                if len(group):
                    actions.add(int(min(group,key=lambda i:(-gains[i],tuple(X[i])))+off))
        scores=dict(zip(sorted(actions,key=lambda h:(tuple(X[h%m]),1+h//m)),s,strict=True))
        site=lambda h:a.index.get(tuple(X[h%m]),-1)
        states.append(dict(t=int(a.n.sum()),H=int(H),chosen=int(choice[0]),leader=int(seq[0]),
                           left_slate=[a.index.get(tuple(x),-1) for x in X[flags]],
                           menu=[dict(h=int(h),id=site(h),left=bool(flags[h%m]),cost=int(1+h//m),
                                      kg=float(sc),paid=bool(self.paid[h%m]),funded=seq.count(h))
                                 for h,sc in scores.items()]))
        return choice,s,flip
    plan.compare=menu
    r["report"]=end
    out=r["optimize"](A.runner.BlackBoxProblem(prob),300,"SCAP-C",seed)
    a,model,var,event,snap=[last[k] for k in ("a","model","var","event","snap")]
    f,p,sol=snap
    idx=np.arange(len(a.n))
    mu,sd=model.predict(a.u,idx)
    true,sigma=prob.true_means_and_stds(a.x_int)
    ok=prob.is_truly_feasible(a.x_int)
    # One-factor scoring diagnostics on this fixed history only, after optimize returns.
    V=var.predict(a.u,idx)[:,2]
    base=var.predict(a.u)[:,2]
    def event_score(m,s,v):
        return (softmax(-event.loss)[0]*ndtr((-m-event.z*v)/s)+
                softmax(-event.loss)[1]*ndtr((-m-event.q*v)/s))
    def score_true_mean():
        return event.predict(a.u,idx,true[:,2],sd[:,2],var,a)[0]
    pg=A.variance_event.gaussian(event.tau,event.alpha,mu[:,2],sd[:,2],*var.quadrature(a.u,idx))[1]
    pm=score_true_mean()
    vs=event_score(mu[:,2],sd[:,2],sigma[:,2])
    both=event_score(true[:,2],sd[:,2],sigma[:,2])
    point=event_score(mu[:,2],sd[:,2],np.sqrt(V))
    def intervention(i):
        # Terminal score perturbation only. This is never an alternative online rule.
        def forced(v):
            ps=p.copy()
            ps[i]=v
            return D.solve(f,ps)
        def hv(solution):
            sel=solution.indices
            return C.B.compute_hv_2d(true[sel[ok[sel]],:2],prob.hv_ref)/.974393
        high=forced(1.)
        gain=high.value-sol.value
        cutoff=None
        if gain>1.e-12:
            lo,hi=.75,1.
            for _ in range(32):
                mid=(lo+hi)/2
                if forced(mid).value > sol.value+1.e-12:hi=mid
                else:lo=mid
            cutoff=hi
        return dict(gain=gain,hvr_if_one=hv(high),selected_if_one=bool(i in high.indices),improvement_cutoff=cutoff)
    sites=[]
    for i in idx:
        if a.u[i,0]>=.5:continue
        sites.append(dict(i=int(i),x=a.x_int[i],ok=bool(ok[i]),n=int(a.n[i]),k=int(var.K[i]),E=int(a.E[i]),
                         ybar=a.ybar[i,2],samp_sd=np.sqrt(a.S[i,2]/max(1,a.n[i]-1)),mu=mu[i,2],se=sd[i,2],
                         truth=true[i,2],true_sd=sigma[i,2],shared_sd=np.sqrt(base[i]),pred_sd=np.sqrt(V[i]),
                         p=p[i],pg=pg[i],point=point[i],true_mu=pm[i],true_sd_score=vs[i],both=both[i],
                         selected=bool(i in sol.indices),f=f[i],intervention=intervention(i)))
    return dict(seed=seed,odds=event.odds,q=event.q,weights=softmax(-event.loss),splits=[len(t) for t in var.trees],
                G_axes=var.axes[2],unique=out['n_unique'],sites=sites,states=states)
if __name__=='__main__':
    for seed in map(int,sys.argv[1:]):
        obj=trace(seed)
        path=Path(f'rztrace_{seed}.json')
        raw=json.dumps(obj,default=lambda z:z.tolist(),allow_nan=False)
        if path.exists():
            previous=json.loads(path.read_bytes())
            assert previous['states']==json.loads(raw)['states']
            assert [x['p'] for x in previous['sites']]==[x['p'] for x in json.loads(raw)['sites']]
        path.write_text(raw)
        print(seed,len(obj['states']),max((x for x in obj['sites'] if x['ok']),key=lambda x:x['p']),flush=True)
