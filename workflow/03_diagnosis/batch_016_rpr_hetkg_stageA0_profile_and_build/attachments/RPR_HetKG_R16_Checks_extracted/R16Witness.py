"""Round 16 algebraic fixtures. Optional pinned repository root as first argument.
No benchmark or optimizer calls. Finite deterministic tests, including a
ranking reversal for the Gaussian rank experiment in a one-call menu."""
from itertools import product
from math import exp,pi,sqrt,isclose
from pathlib import Path
import sys
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtri,ndtr
from CoverageDP16 import coverage_and_deletions
pinned = len(sys.argv)>1
if pinned:
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
    from s_hetmoo_v8.pareto_dp_v8 import solve_robust_pareto_all_deletions as solve
    from s_hetmoo_v8.analytic_switch_v8 import analytic_switch_score,K,T
    from s_hetmoo_v3.fh_chv_kg import realized_utility

def check(x,y,tol=2e-12):
    assert isclose(x,y,abs_tol=tol,rel_tol=tol),(x,y)

# Exhaustive realized-utility identity. Rectangle endpoints in tenths.
def density_fixture():
    f=np.array([[2,8],[3,6],[5,3],[5,3],[8,2],[6,5]],int)
    tested=0
    for assignment in product((-1,0,1),repeat=len(f)): # absent, bad, good
        use=np.array(assignment)>=0
        a=f[use]
        ok=np.array(assignment)[use]==1
        all_area=good=multi_bad=exc_bad=0
        for i,j in product(range(10),repeat=2):
            inside=(a[:,0]<=i)&(a[:,1]<=j)
            count=int(inside.sum())
            success=bool((inside&ok).any())
            all_area+=int(count>0)
            good+=int(success)
            exc_bad+=int(count==1 and not success)
            multi_bad+=int(count>=2 and not success)
        direct=good-3*exc_bad
        assert direct==4*good-3*all_area+3*multi_bad
        if pinned:check(realized_utility(a/10,ok),direct/100)
        tested+=1
    print('Realized identity passed',tested,'assignments. Frozen evaluator checked:',pinned)

def mg():
    f=np.array([[.9436,.8502],[.9432,.8504]])
    A,B=(1-f).prod(axis=1)
    I=(1-f.max(axis=0)).prod()
    p=.78
    v=(A+B-2*I)*(4*p-3)+I*p
    neutral=(A+B-I)*(4*p-3)
    check(v-neutral,3*(1-p)*I)
    if pinned:
        w=solve(f,[p,p])
        check(w.lower,v)
        check(w.worst_returned,v)
        check(max(w.deletion_values),max(A,B)*(4*p-3))
        check(v,p*realized_utility(f,[True,True])+(1-p)*realized_utility(f,[False,False]))
        higher=solve(f,[.75,.75])
        check(higher.lower,.75*I)
    print('Illustration only at p=.78 using rounded MG coordinates')
    print('areas',A,B,'intersection',I,'legacy pair',v,'neutral',neutral,'best singleton',max(A,B)*(4*p-3))
    print('gain over best singleton from bonus',(v-neutral)/(v-max(A,B)*(4*p-3)))

def reversal():
    c=.75;beta=.25
    f=np.array([[.4,.6],[.6,.4],[.2,.7]])
    A,B,D=(1-f).prod(1)
    I=(1-f[:2].max(0)).prod()
    check(A,B);check(A,D)
    def moments(p,rho):
        # E[(P'-c)_+] and P(P'>=c) from independent scalar integration
        a=ndtri(p);s=sqrt(1-rho*rho);cut=(s*ndtri(c)-a)/rho
        integrand=lambda z: (ndtr((a+rho*z)/s)-c)*exp(-.5*z*z)/sqrt(2*pi)
        val=quad(integrand,max(cut,-12),12,epsrel=1e-12,epsabs=1e-15)[0]
        prob=ndtr(-cut)
        if pinned:
            check(float(K(p,rho,c)),val)
            check(float(T(p,rho,c)),prob,max(2e-12,2e-16/rho))  # CDF threshold roundoff scales as eps/rho
        return val,prob
    print('rho, singleton A or B, alternate D, coupled B, covered B, forced-choice fractional loss')
    for r in (5e-3,1e-3,1e-4,1e-5,1e-6):
        p=ndtr(ndtri(c)-r)
        d=c+beta*sqrt(r)
        k,t=moments(p,r)
        kd,_=moments(d,r)
        single=A*k/beta
        alt=D*kd/beta
        twin=(A+B-2*I)*k/beta+I*(c*t+k)
        covered=(A+B-I)*k/beta
        if pinned:
            sol=solve(f[:1],[p])
            for j,prior,expected in [(1,p,single),(2,d,alt)]:
                check(analytic_switch_score(f[:1],np.array([p]),sol,j,f[j],[0.,0.],prior,r),expected)
            # Verify the full two-cover solution on either side of the threshold.
            for z in (-2.,0.,1.,1.5,3.,5.):
                pp=ndtr((ndtri(p)+r*z)/sqrt(1-r*r))
                chk=(A+B-2*I)*(pp-c)/beta+I*pp if pp>=c else 0.
                check(solve(f[:2],[pp,pp]).lower,chk)
        assert twin>alt>covered>=single
        print(r,single,alt,twin,covered,1-alt/twin)
    print('Coupled B limit',I*c*ndtr(-1.))

def jump():
    # At eligibility the original pair jump is .075, the coverage alternative
    # changes only linearly to the right. The input order is by increasing x.
    for t in (7499,7500,7501):
        if pinned:
            w=solve([[.1,.5],[.5,.1]],[t/10000,.90])
            check(w.lower,.27 if t<7500 else .345+.8*(t/10000-.75))
        # Coefficients in units of 1/10000. Zero is equivalent to removal here.
        v,dele=coverage_and_deletions([1,5],[5,1],[max(0,4*t-30000),6000])
        check(v/1e6,.27+.2*max(0,4*t/10000-3))
    print('Legacy jump .075 vs continuous robust coverage at threshold checked.')

if __name__=='__main__':
    density_fixture()
    mg()
    reversal()
    jump()


def weak_link():
    """Even the paid site's margin correlation with the sensor can tend to zero."""
    c=.75; beta=.25; a=.24; I=.16
    f=np.array([[.4,.6],[.6,.4]])
    zc=ndtri(c)
    print('Weak link. Signal loading and margin correlation both r.')
    print('r, paid loading, simultaneous threshold, joint B, relative loss')
    for r in (1e-2,1e-3,1e-4):
        # Use exact z-score parameterization, stable (sqrt(1-a^2)-1)/a.
        g=zc-r*r
        th=lambda l:r*r/l-zc*l/(1+sqrt(1-l*l))
        ca,cb=th(r*r),th(r)
        assert 0<cb<ca<1.01
        def v(z):
            p0=ndtr((g+r*r*z)/sqrt(1-r**4))
            p1=ndtr((g+r*z)/sqrt(1-r*r))
            if z<cb:return 0.
            if z<ca:return a*(p1-c)/beta
            return (a-I)*((p0-c)+(p1-c))/beta+I*max(p0,p1)
        if pinned:
            for z in (-.5, .25, .7, 1.25, 2.5):
                u=ndtr((g+r*r*z)/sqrt(1-r**4))
                w=ndtr((g+r*z)/sqrt(1-r*r))
                check(v(z),solve(f,[u,w]).lower)
        def normal(z):return exp(-z*z/2)/sqrt(2*pi)
        joint=quad(lambda z:normal(z)*v(z),cb,12,points=[ca],epsabs=1e-13)[0]
        zs=ndtri(c+beta*sqrt(r))
        q=lambda z,maxz:max(0.,ndtr((maxz+r*z)/sqrt(1-r*r))-c)*a/beta
        alt=quad(lambda z:normal(z)*q(z,zs),-12,12,epsabs=1e-13)[0]
        loc=quad(lambda z:normal(z)*q(z,g),cb,12,epsabs=1e-13)[0]
        assert alt>loc
        if r<=1e-3:assert joint>alt
        print(r,r*r,ca,joint,1-alt/max(alt,joint))
    assert abs(joint-I*c*ndtr(-1))<2e-5
if __name__=='__main__':
    weak_link()

