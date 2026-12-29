"""Deterministic numerical property tests, no simulated trajectories or held-out data."""
from R26_PathA import config, check, P, np
from R26_Part2 import OUT,dump
from R26_Forensics import read
from scipy.special import ndtri
from collections import Counter
def checks():
    rng=np.random.default_rng(100)
    cfg=config(P.ARM)
    aq=cfg['Policy'].choose.__globals__
    solve,inside,Plan=aq['solve'],aq['inside'],aq['Plan']
    measure=Counter()
    maxerr=0.
    for sample in range(40):
        m=6
        f=rng.integers(-2,13,size=(m,2))/10
        paid=rng.random(m)<.7
        if sample==0:paid[:]=False
        if sample==1:paid[:]=True
        p=rng.uniform(.002,.998,m)
        p[0]=.75
        X=np.arange(m)[::-1,None]
        for local in (False,True):
            A=rng.normal(size=(m,m))
            M=A@A.T+np.eye(m)*.01
            A=rng.normal(size=(m,m))
            L=A@A.T+np.eye(m)*.01
            t=rng.random(m)
            g=-ndtri(p)*np.sqrt(M.diagonal()+t*t*L.diagonal())
            plan=Plan(f,paid,g,np.ones(m),M,L,t,rng,p,X,local)
            sol=solve(f[paid],p[paid])
            err=abs(sol.value-(p-.75)@plan.slope)
            maxerr=max(maxerr,err)
            assert err<1.e-12
            prob=rng.random((48,m))
            assert np.all(inside(f,prob)>=(prob-.75)@plan.slope-1.e-12)
            measure['support_draws']+=len(prob)
            if plan.label is not None:
                i=plan.label
                u=np.linspace(0,1,101)
                scenario=np.tile(p,(len(u),1));scenario[:,i]=u
                value=inside(f[paid],scenario[:,paid])-sol.value
                area=np.prod((1-f[i]).clip(0))
                assert np.all(value>=np.maximum(0,plan.prize-4*area*(1-u))-1.e-12)
                assert np.all(value<=plan.prize*np.maximum(0,4*u-3)+1.e-12)
                measure['endpoint_bound_draws']+=len(u)
                for k in (1,2,5):
                    mpost,lpost,_=plan.state([m+i]*k)
                    v=M[i,i]/(1+2*k*M[i,i])+t[i]**2*L[i,i]/(1+k*L[i,i]/2)
                    assert abs(v-(mpost[i,i]+t[i]**2*lpost[i,i]))<1.e-11
                    measure['scalar_variances']+=1
            for H in (1,2,3,6,15):
                greedy,gap=plan.greedy(H)
                assert gap>=-1.e-10
                paid_for=[]
                score=plan.kg
                def observed(act,z):
                    paid_for.append(sum(1+h//m for h in act))
                    return score(act,z)
                plan.kg=observed
                h,v=plan.compare(greedy,rng,X,H)
                plan.kg=score
                assert paid_for and all(c==H for c in paid_for) and 1+h//m<=H
                assert np.isfinite(v).all() and min(v)>-1.e-11
                measure['menus']+=1
                measure['funded_plans']+=len(v)
    proof=check()
    assert proof['total']==1100 and proof['sha']==read(OUT/'prototype.json')['sha']
    return dict(measurements=measure,max_affine_error=maxerr,invariance=proof['invariance']['passed'])
if __name__=='__main__':
    ans=checks()
    print(ans)
    dump(OUT/'property_checks.json',ans)
