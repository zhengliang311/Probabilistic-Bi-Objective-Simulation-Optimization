"""From the patched repository root, run python -W error SCAP_R3_Horizon_Checks.py.
Uses fixed arrays and artificial deterministic response streams only.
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

from s_hetmoo_scap.variance_event import split_gain, gaussian
from s_hetmoo_scap.acquisition_report import added_hv, discovery
from s_hetmoo_cov.coverage_dp import realized_utilities
from s_hetmoo_scap.runner import optimize
loc = sum(len((base/'s_hetmoo_scap'/s).read_bytes().splitlines()) for s in
          ['runner.py','acquisition_report.py','mean_proposals.py','__init__.py','variance_event.py'])
assert loc<=1100
import hashlib
src=''.join(f'{x.relative_to(base)}:{hashlib.sha256(x.read_bytes()).hexdigest()}\n' for x in sorted((base/'s_hetmoo_scap').glob('*.py')) if not x.name.startswith('test'))
assert hashlib.sha256(src.encode()).hexdigest()=='ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b'
print('R3', 'core LOC',loc,'source digest matched')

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
    for n in range(1,17):
        var._screen(2,x[:n],np.arange(n),np.ones(n),np.tile(panel,8)[:n],1.,False)
    assert bool(var.trees[2]) == want and var.tests[2]==1
print('channel fits, null and forward split fixtures passed')

off=Plan(np.array([[0.,.98],[.5,0.]]),np.array([False,True]),np.array([-10.,0.]),
         np.ones(2),1e-6*np.eye(2),.5*np.eye(2),np.full(2,ndtri(.95)/2),np.random.default_rng(11))
assert sorted(off.greedy(3)[0])==[0,3]
for h in range(1,21):
    plan,_=off.greedy(h)
    assert sum(1+a//2 for a in plan)==h
    q=[(off.value(plan[:j]+plan[j+1:])-off.value(plan))/(1+a//2) for j,a in enumerate(plan)]
    assert q[0]>=max(q)-1e-12
assert [off.greedy(h)[0][0] for h in range(2,16)]==[3]*7+[0]*7
print('first-action horizon witness passed')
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
    assert calls[0][0]==base_plan
    assert calls[1][0]==result and result[1:]==base_plan[1:]
def isolated(p,paid):
    z=ndtri(p)
    f=lambda x: max(0.,4*ndtr(np.sqrt(2)*z+x)-3)*np.exp(-.5*x*x)/np.sqrt(2*np.pi)
    return quad(f,ndtri(.75)-np.sqrt(2)*z,np.inf,epsabs=1e-15)[0]-paid*max(0.,4*p-3)
values=[isolated(.78,True),isolated(.5,False),isolated(.0008,False)]
assert_allclose(values,[.32240529040997,.125,2.809650950896e-8],rtol=2e-10)
print('funded deletion priority, common suffix, equal-cost exchange, common scenarios, exact isolated values',values)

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
        event.observe(row[j],fore[j],j>7, -1. if j<=7 else 1.)
    snap=report(arc,model,var,event)
    assert_allclose(event.mix_loss,np.log(2)-np.logaddexp(*-event.loss),atol=1e-12)
    assert event.q>=event.z and np.isfinite(event.resid).all()
    return arc,model,var,event,snap,row,fore

for route in 'ABC':
    left=fitted(route,.1,True)
    right=fitted(route,1.,True)
    assert left[2].T[0,2]!=right[2].T[0,2]
    for i in (5,6):
        assert_array_equal(left[i],right[i])
    assert_array_equal(left[1].P,right[1].P)
    assert_array_equal(left[3].resid,right[3].resid)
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
    assert np.isfinite(row).all() and (row[:,1]>0).all()
    if zero:
        assert_array_equal(p,[1.,1.,0.])
    for i in range(60):
        e.observe(row[i%3],fc[i%3],i%3==2)
    p,row,fc=pred()
    assert np.isfinite(p).all() and np.isfinite(e.loss).all() and np.isfinite(e.q)
    assert ((fc>0)&(fc<1)).all()
    assert_allclose(e.mix_loss,np.log(2)-np.logaddexp(*-e.loss),atol=1.e-10)
print('extreme margin, zero-noise threshold and forecast clipping passed')

# Recover the scale-displacement examples from the rounded dossier.
from scipy.special import logsumexp
for kk,means,children,want in [
    ([12,4],[.003584,.561757],[.001085,.005345],11.8323),
    ([10,6],[.070365,.027422],[.00548,.001894],-2.645)]:
    k=np.array(kk,float)
    t=k*means
    v=np.array(children)
    def ll(x):
        return -.5*(k @ np.log(x)+t @ (1/x))
    den=ll(np.full(2,t.sum()/k.sum()))
    direct=2*(logsumexp([ll(v*4.**i)-den for i in range(-3,4)])-np.log(7))
    assert_allclose(split_gain(k,t,v),direct,atol=1e-11)
    assert_allclose(direct,want,atol=.002)
    assert direct <= 2*(ll(t/k)-den)+1e-10
    assert_allclose(split_gain(k,1.e4*t,1.e4*v),direct,atol=1e-11)
    print('rounded panel df',kk,'2 log e',round(direct,6),'two-child GLR',round(2*(ll(t/k)-den),6))
# Duplicate refresh, whole-block expiry and early crossing.
for positive in (False,True):
    obj=Variance(prob)
    obj.pending[2]=(0,1,0,.5,np.array([1.,1.e4]))
    x=np.array([[0.],[1.]]*9)
    k=np.ones(18)
    k[15]=2
    t=k*np.array([1.,1.e4 if positive else 1.]*9)
    when=None
    for n in range(1,19):
        for duplicate in range(2):
            obj._screen(2,x[:n],np.arange(n),k[:n],t[:n],1.,False)
        if obj.tests[2] and when is None:
            when=n
    assert obj.tests[2]==1 and bool(obj.trees[2])==positive
    assert (when<16 if positive else when==16)
print('early crossing, one spending charge, and whole-block expiry passed')

# Strict-antichain gain, including empty, overlapping, out-of-box and negative corners.
test=np.array([[-.1,.2],[1.1,.2],[.3,.4],[.6,.6],[.4,.8],[.7,.3],[.9,.2]])
for front in [np.empty((0,2)),np.array([[.7,.3],[.2,.8],[.4,.5]])]:
    def hv(points):
        return realized_utilities(points,np.ones(len(points),bool)).h_pos
    assert_allclose(added_hv(test,front),[hv(np.vstack([front,z]))-hv(front) for z in test],atol=1e-12)
# At maximum size, the highest site index is 62. Keep all bits signed-positive.
f=np.repeat([[.25,.25]],63,axis=0)
labels=np.zeros((2,63),bool)
labels[:,62]=True
labels[1,0]=True
cover,mass=discovery(f,labels,np.arange(63)==0)
assert cover.shape==(1,63) and cover[0,62] and cover.sum()==1
assert_allclose(mass,[.75**2/2])
print('Hv marginal and bitset boundary passed')

# Prove the DCT scaling and centering on a deterministic design.
rng=np.random.default_rng(19)
U=rng.random((30,12))
prof=SimpleNamespace(domain_type='profile')
Z=Variance(prof)._map(U)
axes=np.array([2,13,14])
c=_Channel(Z,np.ones(len(Z)),np.linspace(.3,2,len(Z)),{1:(0,.5)},axes,'C',1.,None,12)
assert_allclose(c.units,np.sqrt([12,144,144]))
X=c.design(Z)
assert_allclose(X[:,:2].T @ X[:,2:],0.,atol=1.e-12)
# Check Gaussian envelope, sign, missing evidence, ECDF ties and no lookahead.
arc,model,var,e,snap,_,_=fitted('A')
ids=np.arange(len(arc.n))
mu,sd=model.predict(arc.u,ids)
w=16/(arc.n+16)
gp=arc.ybar[:,2]-model.d[:,2]*model.a[:,2]
pure=np.diag(model.cov(arc.u,2))
assert_allclose(sd[:,2]**2,w*pure+(1-w)*model.d[:,2]+w*(1-w)*(gp-arc.ybar[:,2])**2,atol=1e-11)
e=Event(prob)
for val in (0.,1.,2.,5.,-.5):
    e.observe(np.array([0.,1.]),np.array([.4,.3]),val>0,val)
assert_allclose(e.q,5.)
previous=e.resid.copy()
e.observe(np.array([0.,1.]),np.array([.7,.3]),True)
assert_array_equal(previous,e.resid)
p,rows,fc=e._scores(arc.u,ids,mu[:,2],sd[:,2],var)
tg,pg=gaussian(prob.tau_e,prob.alpha,mu[:,2],sd[:,2],*var.quadrature(arc.u,ids))
assert np.all(p<=pg+1e-14)
assert_allclose(fc[:,1],((tg+np.array([sum(previous>(prob.tau_e-m)/d) for m,d in rows]))/6).clip(1e-12,1-1e-12))
e2=Event(prob)
for val in (-1.,-2.,-3.):
    e2.observe(np.array([0.,1.]),np.array([.4,.3]),False,val)
assert e2.q==e2.z
assert_allclose(e2._scores(arc.u,ids,mu[:,2],sd[:,2],var)[0],pg)
print('hybrid units, mixture uncertainty, one-sided empirical tail and clean streams passed')

# End-to-end deterministic fixtures. No benchmark or held-out bank is loaded.
def toy(domain):
    d=5
    return SimpleNamespace(dim=d,x_lower=np.zeros(d,int),x_upper=np.full(d,10),domain_type=domain,
       tau_e=0.,alpha=.05,hv_ref=(1.2,1.4),normalize=lambda x:np.asarray(x,float)/10,
       denormalize_to_int=lambda u:np.rint(np.clip(u,0.,1.)*10).astype(int),
       simulate=lambda x,g:np.array([x[0]/10,1-x[0]/10+.001*x[1],x[2]/10-.5])+
           np.array([.03,.04,.05*(1+x[3]/10)])*g.normal(size=3))
for domain in ('box','profile'):
    for arm in ('A','C','A-NoCrossSiteVar','C-NoCrossSiteVar','A-Raw','A-ZeroRep','A-Hom','A-ObjOnlyKG','A-FixedStage'):
        result=optimize(toy(domain),64,arm,100)
        acts=result['actions']
        assert sum(b['cost'] for b in acts)==64 and len(result['report_inputs'])==64
        assert all(b.get('slate_size',0)<=63 for b in acts)
        if arm.endswith('NoCrossSiteVar'):
            assert result['cross_site_var_updates']==0
        if arm.endswith('ZeroRep'):
            assert all(b['cost']==1 for b in acts)
        assert_allclose(result['mix_loss'],np.log(2)-np.logaddexp(*-np.array(result['expert_losses'])),atol=1e-10)
        if arm=='A':
            assert result['actions']==optimize(toy(domain),64,arm,100)['actions']
print('18 artificial end-to-end route/control cases and two deterministic reruns passed')
