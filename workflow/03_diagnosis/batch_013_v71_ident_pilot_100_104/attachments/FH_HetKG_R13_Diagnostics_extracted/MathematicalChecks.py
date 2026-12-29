"""Small independent witnesses. No simulator or historical data."""
import warnings,json,itertools,sys
from pathlib import Path
from types import SimpleNamespace
from functools import lru_cache
import numpy as np
from scipy.stats import norm
from scipy.special import ndtr
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7_1 import allocation_v7_1 as a
# Always feasible paid design and no alternative. Posterior mean displacement .1.
s=float(a._sd(np.array([[.02,0.]]),np.array([[.02,0.]]),[1])[0,0,0])
ap=float(a._area(np.array([[.99,0.]]),np.array([[[s,0.]]]),np.empty((0,2)))[0,0])
assert abs(ap-(.01*norm.cdf(.1)+.1*norm.pdf(.1)))<1e-14
# Symmetric release price vs enumeration of all stopping policies, using
# a toy four-bin Bayesian report problem at depth 2. Positive option value.
prior=np.array([.6,.4])
P=np.array([[.4,.3,.2,.1],[.05,.15,.3,.5]])
# Actions keep, add. One unit exclusive area, loss multiplier 3.
U=np.array([[0.,0.],[1.,-3.]])
def value(p):return (U@p).max()
def children(p):
    for s0 in P.T:
        x=p*s0
        yield x.sum(),x/x.sum()
u0=value(prior)
states=list(children(prior))
def expected_more(p):return sum(q*value(r) for q,r in children(p))
def reward(mask):
    return (sum(q*(expected_more(p) if a0 else value(p)) for a0,(q,p) in zip(mask,states))-u0,
            1+sum(q for a0,(q,p) in zip(mask,states) if a0))
pairs=[reward(b) for b in itertools.product((False,True),repeat=4)]
best=max(a0/b for a0,b in pairs)
fixed=max(a0/b for a0,b in (pairs[0],pairs[-1]))
def snell(rho):return sum(q*max(value(p),expected_more(p)-rho) for q,p in states)-rho-u0
assert abs(snell(best))<1e-14 and best>fixed+1e-5
for rho in np.linspace(0,1,31):
    assert abs(snell(rho)-max(a0-b*rho for a0,b in pairs))<1e-13
    assert abs(best-rho)<=abs(snell(rho))+1e-12
# Test two distinct posteriors for identical bin count and sign, but distinct first bin.
q1=P*np.array([[.9,.4,.3,.2],[.2,.7,.4,.8]])
def mark_posterior(k,l):
    p=prior*q1[:,k]*P[:,l]
    return p[0]/sum(p)
assert abs(mark_posterior(0,1)-mark_posterior(1,0))>.01
# A direct numerical reproduction of the unsafe trial in _safe_quantile.
x=SimpleNamespace(mu=np.array([[-38.4,38.4]]),sd=np.ones((1,2)),log_safe=np.zeros((1,2)),
                  log_weights=np.log(np.full((1,2),.5)))
with warnings.catch_warnings(record=True) as ws:
    warnings.simplefilter('always')
    ans=float(a._safe_quantile(x,np.array([[110.]]),1/3)[0,0])
truth=norm.ppf(2/3)-38.4
assert abs(ans-truth)<1e-10
# Safer trial. Test on a positive subnormal, with overflow traps enabled.
def guarded(mid,lo,hi,err,density):
    move=mid-lo if err>0 else hi-mid
    if err==0:return mid
    if move<=0 or density<=0 or np.log(abs(err))>=np.log(density)+np.log(move):
        return .5*lo+.5*hi
    t=mid-err/density
    return t if lo<t<hi else .5*lo+.5*hi
with np.errstate(over='raise',divide='raise',invalid='raise'):
    assert guarded(.1,-1.,1.,.2,np.float64(1e-320))==0.
print(json.dumps(dict(geometric_increment=ap-.01,single_action_latent_increment=0.,adaptive_rate=best,static_rate=fixed,
                      different_first_bin=[mark_posterior(0,1),mark_posterior(1,0)],
                      newton_warnings=[str(w.message) for w in ws],quantile=ans,reference=truth),indent=2))

