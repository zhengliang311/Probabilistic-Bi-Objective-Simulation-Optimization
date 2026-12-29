"""Review fixtures only. From a patched repository root run
python -W error SCAP_R2_Checks.py now
or substitute horizon. No simulator, evaluation bank, or experiment is called.
"""
from pathlib import Path
from types import SimpleNamespace
import sys
import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from scipy.special import ndtr, ndtri
from scipy.integrate import quad
base = Path.cwd() / 's_hetmoo_2026'
sys.path.insert(0, str(base))
from s_hetmoo_scap.mean_proposals import Archive, MeanModel
from s_hetmoo_scap.variance_event import Event, Variance, _center, _Channel
from s_hetmoo_scap.acquisition_report import Plan, Policy, report

assert len(sys.argv)==2 and sys.argv[1] in ('now','horizon')
horizon = sys.argv[1] == 'horizon'
loc = sum(len((base/'s_hetmoo_scap'/s).read_bytes().splitlines()) for s in
          ['runner.py','acquisition_report.py','mean_proposals.py','__init__.py','variance_event.py'])
assert loc<=1100
print(sys.argv[1], 'core LOC',loc)

K = np.arange(6,801)
for R in (1e-12,1e-4,.05,1e12):
    for u in (1e-11,1e-4,.05,1.):
        fitted = (K*u + 2*_center(K*u,K,R))/(K+2)
        assert np.all(abs(fitted/u-1) <= 2/(K+2)+1e-14)
assert _center(0.,0.,.9)==.9
print('relative shrinkage bound and empty-cell fallback passed')

U=np.arange(12)[:,None]/11
T=np.repeat([1e-4,.05],6)
for route in 'ABC':
    channel=_Channel(U,np.ones(12),T,{} if route=='B' else {1:(0,.5)},
                     np.array([0]),route,T.mean(),None)
    assert np.isfinite(channel.theta).all() and np.linalg.eigvalsh(channel.cov).min()>0
    if route=='A':
        assert_allclose(np.exp(channel.theta),channel.b/(channel.a-1))
        assert np.exp(channel.theta[0]) < .000125

prob=SimpleNamespace(dim=3,x_lower=np.zeros(3,int),x_upper=np.full(3,10),
    domain_type='box',tau_e=0.,alpha=.05,hv_ref=np.array([1.3,1.4]),
    normalize=lambda x:np.asarray(x,float)/10,
    denormalize_to_int=lambda u:np.rint(np.clip(u,0.,1.)*10).astype(int))
for panel,want in [([1.,100.],True),([1.,1.],False),([100.,1.],False),([0.,0.],False)]:
    var=Variance(prob)
    var.pending[2]=(0,1,0,.5,np.array([1.,100.]))
    x=np.tile([[0.],[1.]],(8,1))
    for n in (15,16):
        var._screen(2,x[:n],np.arange(n),np.ones(n),np.tile(panel,8)[:n],1.,False)
        assert bool(var.trees[2]) == (n==16 and want)
print('channel fits, null and forward split fixtures passed')

off=Plan(np.array([[0.,.98],[.5,0.]]),np.array([False,True]),np.array([-10.,0.]),
         np.ones(2),1e-6*np.eye(2),.5*np.eye(2),np.full(2,ndtri(.95)/2),np.random.default_rng(11))
assert off.greedy(3)[0]==[3,0]
for base_plan in [[0],[1],[0,1,2],[3,1,0],[0,3],[2,2,1]]:
    calls=[]
    def spy(a,n,inc):
        calls.append((list(a),n))
        return np.full(len(n),len(calls))
    off.kg=spy
    result, gains, flipped=off.compare(base_plan,np.random.default_rng(7),0.)
    assert flipped and gains==[1.,2.] and result[0]%2!=base_plan[0]%2
    def cost(a):
        return sum(1+i//2 for i in a)
    assert cost(result)==cost(base_plan) and calls[0][1] is calls[1][1]
    assert calls[0][0]==(base_plan if horizon else base_plan[:1])
    assert calls[1][0]==(result if horizon else result[:1])
def isolated(p,paid):
    z=ndtri(p)
    f=lambda x: max(0.,4*ndtr(np.sqrt(2)*z+x)-3)*np.exp(-.5*x*x)/np.sqrt(2*np.pi)
    return quad(f,ndtri(.75)-np.sqrt(2)*z,np.inf,epsabs=1e-15)[0]-paid*max(0.,4*p-3)
values=[isolated(.78,True),isolated(.5,False),isolated(.0008,False)]
assert_allclose(values,[.32240529040997,.125,2.809650950896e-8],rtol=2e-10)
print('first action, equal-cost exchange, common scenarios, exact isolated values',values)

def fitted(route,spread=1.,local=False):
    arc,clean=Archive(prob),Archive(prob)
    for j in range(12):
        y=np.array([.1+j/20,.7-j/24,-.3+.04*j])
        x=np.array([j%11, j*3%11,j//2])
        for a in (arc,clean):
            a.add(x,y+np.arange(-1,2)[:,None]*np.array([.05,.1,.025*(1+j//6)]),3*j)
    arc.add(arc.x_int[0],arc.ybar[0]+np.array([[-1.],[1.]])*spread,36,is_discretionary_pair=True)
    var=Variance(prob,route,no_cross_site_var_update=local).fit(arc,None,False,clean)
    ids=np.arange(len(arc.n))
    model=MeanModel(prob).fit(arc,var.shared.predict(arc.u,ids),det=var.zero)
    event=Event(prob)
    mu,sd=model.predict(arc.u,ids)
    _,row,fore=event.predict(arc.u,ids,mu[:,2],sd[:,2],var,arc)
    for j in range(12):
        event.observe(row[j],fore[j],j>7)
    snap=report(arc,model,var,event)
    assert_allclose(event.mix_loss,np.log(2)-np.logaddexp(*-event.loss),atol=1e-12)
    assert np.isfinite(event.beta).all() and 0<event.cov.item()<=1.
    return arc,model,var,event,snap,row,fore

for route in 'ABC':
    left=fitted(route,.1,True)
    right=fitted(route,1.,True)
    assert left[2].T[0,2]!=right[2].T[0,2]
    for i in (5,6):
        assert_array_equal(left[i],right[i])
    assert_array_equal(left[1].P,right[1].P)
    assert_array_equal(left[3].beta,right[3].beta)
    assert_array_equal(left[4][1][1:],right[4][1][1:])
    arc,model,var,event,snap,*_=fitted(route)
    orig=Plan.greedy
    def capture(self,*args,**kw):
        sd=np.sqrt(np.diag(self.K))
        have=ndtr(-self.g/sd)[self.paid]
        for f,p in zip(self.f[self.paid],have):
            possible=snap[1][(snap[0]==f).all(1)].clip(1e-12,1-1e-12)
            assert min(abs(possible-p)) < 1.e-10
        return orig(self,*args,**kw)
    Plan.greedy=capture
    try:
        for H in [1,2,10]:
            x,r,diag=Policy(np.random.default_rng(9)).choose(arc,model,var,snap,H,False)
            assert r in (1,2) and r<=H and len(diag['kg'])==2
            assert np.isfinite(diag['kg']).all()
    finally:
        Plan.greedy=orig
print('ABC fixed-sample log loss, local-only spread isolation, plan anchors and action checks passed')

# Extreme margins and exact deterministic equality, using only fixed arrays.
for zero in [False,True]:
    vv=0. if zero else 1.e-12
    stub=SimpleNamespace(clean=None,quadrature=lambda X,ids:(np.full((len(X),1),vv),np.ones(1)),
                         predict=lambda X,ids:np.full((len(X),3),vv))
    X=np.zeros((3,3))
    e=Event(prob)
    def pred():
        return e.predict(X,-np.ones(3,int),np.array([-.55,0.,.55]),np.zeros(3),stub,
                         SimpleNamespace(n=np.zeros(0,int),E=np.zeros(0,int)))
    p,row,fc=pred()
    assert abs(row[:,0]).max()<=6 and abs(row[:,1]).max()<=1
    if zero:
        assert_array_equal(p,[1.,1.,0.])
    for i in range(60):
        e.observe(row[i%3],fc[i%3],i%3==2)
    p,row,fc=pred()
    assert np.isfinite(p).all() and np.isfinite(e.loss).all() and np.isfinite(e.cov).all()
    assert ((fc>0)&(fc<1)).all()
    assert_allclose(e.mix_loss,np.log(2)-np.logaddexp(*-e.loss),atol=1.e-10)
print('extreme margin, zero-noise threshold and forecast clipping passed')
