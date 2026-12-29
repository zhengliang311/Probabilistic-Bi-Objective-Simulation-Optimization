"""Small independent checks for the Round 24 review, no simulation. Use python -W error.
Optional concrete implementation verification from an experimental checkout with --lab A|B|C PATH_TO_C41900A.
This file does not implement a solver or signal a promotion.
"""
import math, sys, os, hashlib
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
from scipy.special import ndtri
from numpy.testing import assert_allclose
if not __debug__:raise ValueError('do not use -O')
def owner(f,p,paid,name):
    """Deliberately slow integration reference. Uses an independent distinct cell grid."""
    A=np.zeros(len(f))
    X,Y=(np.unique(np.r_[v[v<1],1.]) for v in f.T)
    for x,dx in zip(X,np.diff(X)):
        for y,dy in zip(Y,np.diff(Y)):
            V=(f[:,0]<=x)&(f[:,1]<=y)
            if not V.any():continue
            P=V&paid
            a=p[V].max()
            b=p[P].max() if P.any() else -1.
            if name=='A':
                u=max(0.,4*b-3)
                pi=(u,1-u)
            elif name=='B':
                d=4*(max(a,.75)-max(b,.75))
                pi=((1-d)*(b>=.75),d)
            elif name=='C':
                pi=(1.,0.)
            else:raise ValueError(name)
            for mask,mass,t in zip((P,V),pi,(b,a)):
                w=mask&(p>=t-1e-12)
                if w.any():A[w]+=dx*dy*mass/w.sum()
    return A
def tie(ids,scores,error):
    """All rows with overlapping upper endpoints versus best lower endpoint. Use with a justified error bound."""
    possible=scores+error>=np.max(scores-error)
    return min(ids[possible])
ids=np.array([5,2,3])
s=np.array([1.,1.-2e-15,.9])
for permutation in ([0,1,2],[2,0,1],[1,2,0]):
    assert tie(ids[permutation],s[permutation],3e-15)==2
assert tie(ids,s,0)==5
assert tie(ids,np.array([1.,1.-1e-10,.9]),3e-15)==5
# The optimal antichain contains one of these two. The cellwise relaxation permits both.
assert_allclose(max(.1,.25),.25)
assert_allclose(.75*.1+.25,.325)
# Two tied predictions need not have identical sensitivities. Copying only the first changes its aggregate share.
for k in (1,2,5):
    a=owner(np.zeros((k+1,2)),np.full(k+1,.8),np.ones(k+1,bool),'C')
    assert_allclose(a.sum(),1.)
    assert_allclose(a[:k].sum(),k/(k+1))
# Check the convex envelope, slope and scalar price integral using no MC.
for a,b in ((.31,.18),(.56,.18),(.95,.61),(.12,.04)):
    fun=lambda A,B:B+.5*(A-B)**2
    d=a-b
    assert_allclose(fun(a,b),(a*d-.5*d*d)+b*(1-d))
    eps=1e-5
    assert_allclose([(fun(a+eps,b)-fun(a-eps,b))/(2*eps),(fun(a,b+eps)-fun(a,b-eps))/(2*eps)],[d,1-d],atol=1e-10)
    for z in np.arange(0.,1.01,.1):
        assert fun(a,b)>=b+z*(a-b)-.5*z*z-1e-14
# The best local threshold derivative at p=.748 stays nonzero, while a positive-part surrogate may assign no weight.
assert np.exp(-.5*ndtri(.748)**2)>.79
assert_allclose(owner(np.zeros((1,2)),np.array([.748]),np.array([True]),'B'),[0.])
# Same state and cost, the C comparison weakly improves the sample maximum on the union of menus.
single_pair,singles,other_pair=.0002735962207232323,.00046036760247518405,.0007323456091366705
assert max(single_pair,singles,other_pair)>max(single_pair,singles)
print('Common checks passed: tie ordering, antichain example, duplication limit, convex price, dead zone, union menu')
if len(sys.argv)==1:sys.exit()
_,flag,mode,repo=sys.argv
if flag!='--lab' or mode not in ('A','B','C'): raise ValueError('expected --lab A|B|C PATH')
base=Path.cwd()/'s_hetmoo_2026'
d=base/'s_hetmoo_scap'
sys.path.insert(0,str(base))
from s_hetmoo_scap import acquisition_report as aq,runner
files=[d/n for n in '__init__.py acquisition_report.py mean_proposals.py runner.py variance_event.py'.split()]
digest=hashlib.sha256(''.join(f's_hetmoo_scap/{x.name}:{hashlib.sha256(x.read_bytes()).hexdigest()}\n' for x in files).encode()).hexdigest()
loc=sum(len(x.read_bytes().splitlines()) for x in files)
assert loc<=1100
lean=d/'lean'/'SCAPTheorems.lean'
assert hashlib.sha256(lean.read_bytes()).hexdigest()=='23a9f48b5c09d4e31e357d95d73664d008cc67edfc6a2c02dcfe2dfa68e4b813'
assert lean.read_text().count('#print axioms')==16
rng=np.random.default_rng(0)
gap=1e10
for i in range(50):
    m=3+i%7
    f=rng.choice([-.01,0.,.3,.6,.95,1.,1.2],(m,2))
    paid=rng.random(m)>.5
    p=rng.choice([.02,.32,.749,.75,.76,.89,.89+5e-13,.95],m)
    area=owner(f,p,paid,mode)
    live=aq.ownership_area(f,p,paid) if mode=='C' else aq.ownership(f,p,paid)
    assert_allclose(area,live,rtol=0,atol=2e-15)
    u,v=rng.normal(size=(2,m,m))
    M,L=u@u.T/m,v@v.T/m
    t=rng.random(m)
    g=-ndtri(p)*np.sqrt(np.diag(M)+t*t*np.diag(L))
    plan=aq.Plan(f,paid,g,np.ones(m),M,L,t,rng,p=p)
    actions,err=plan.greedy(7)
    assert err>=-1e-10 and sum(1+j//m for j in actions)==7
    gap=min(gap,err)
    new,_,_=plan.compare(actions,rng,0.)
    assert sum(1+j//m for j in new)==7
    if mode=='C' and actions[0]>=m and paid.any() and (~paid).any():
        first=actions[0]
        other=np.flatnonzero(paid!=paid[first%m])
        a=min(other,key=lambda j:plan.value([j]))
        b=min(range(m),key=lambda j:plan.value([a,j]))
        c=min(other+m,key=lambda j:plan.value([j]))
        r1=np.random.default_rng(i)
        r2=np.random.default_rng(i)
        samples=r2.standard_normal((32,m))
        scores=[plan.kg(q,samples,0).mean() for q in [[first],[a,b],[c]]]
        _,values,_=plan.compare(actions,r1,0.)
        assert_allclose(values,[scores[0],max(scores[1:])],atol=1e-12)
print(mode,digest,loc,'LOC, Lean file unchanged. 50 geometry, gap and cost probes passed. min gap',gap)
sys.path.insert(0,str(Path(repo).resolve()/'workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_c_pruned_r32_screen'))
import run_exp_c as ctr
def local_configure(_):
    ns=vars(runner).copy()
    class Private(aq.Policy):pass
    ns['Policy']=Private
    exec(compile(Path(runner.__file__).read_text(),runner.__file__,'exec'),ns)
    ns['Policy']=Private
    return ns
ctr.configure=local_configure
result=ctr.invariance(mode)
assert result['passed']
print('Fixed-history NoCrossSiteVar',result['checks'])
