"""Deterministic algebra checks for pinned v2. Usage: python -B ParentValueProbe.py PATH_TO_REPO
No optimizer execution, simulation observations or random draws.
"""
import sys,pathlib,json
from math import sqrt, exp, sin, cos, asin, pi
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri, owens_t
root=pathlib.Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
sys.path[:0]=[str(root),str(root/'s_hetmoo_v2')]
from voi_kg import bvnorm_cdf, select_bayes_optimal_frontier

def phi2_reference(a,b,r):
    def integrand(t):
        return exp(-.5*(a*a-2*a*b*sin(t)+b*b)/(cos(t)**2))/(2*pi)
    return ndtr(a)*ndtr(b)+quad(integrand,0,asin(r),epsabs=1.e-13,epsrel=1.e-13)[0]

def positive_hinge(p,h,r):
    if r==0: return max(0., p-h)
    if r==1: return p*(1-h)
    q=ndtri(p)
    z=(q-sqrt(1-r*r)*ndtri(h))/r
    return phi2_reference(z,q,r)-h*ndtr(z)

def test_phi2():
    r=.99999
    z=-sqrt(1-r*r)*ndtri(.75)/r
    pinned=float(bvnorm_cdf(z,0.,r))
    reference=.5*ndtr(z)+owens_t(z,r/sqrt(1-r*r))
    direct=phi2_reference(z,0.,r)
    assert abs(reference-direct)<2e-13
    assert abs(pinned-reference)>3.e-5
    return dict(z=z,rho=r,pinned=pinned,owen=reference,adaptive=direct,error=pinned-reference)

def test_report():
    # Singleton utility is beta^-1 * (posterior feasibility - (1-beta)) * area.
    # Feasible truth for the smaller rectangle B is certain throughout.
    f=np.array([[.1,.1],[.2,.2]])
    p=np.array([.76,1.])
    beta=.25
    adm,proxy=select_bayes_optimal_frontier(f,p,beta)
    u=(p-1+beta)/beta * np.prod(1-f,axis=1)
    assert adm.tolist()==[0] and u[0]<u[1]
    return dict(admitted=adm.tolist(),proxy=float(proxy),utility_A=u[0],utility_B=u[1])

def test_envelope():
    # Admissible reports are empty, A alone and B alone. A and B cannot
    # both be placed on a deterministic non-dominated frontier as A dominates B.
    # g(p)=max(.64,3.24 p-2.43)=.64+3.24(p-h)_+.
    p=.76
    rho=.8
    h=(.64+2.43)/3.24
    def g(x): return max(.64,3.24*x-2.43)
    q=ndtri(p)
    def integrand(t):
        updated=ndtr((q-rho*t)/sqrt(1-rho**2))
        return (g(updated)-g(p))*exp(-.5*t*t)/sqrt(2*pi)
    z=(q-sqrt(1-rho*rho)*ndtri(h))/rho
    direct=sum(quad(integrand,l,r,epsabs=1.e-13,epsrel=1.e-13)[0] for l,r in ((-np.inf,z),(z,np.inf)))
    analytic=3.24*(positive_hinge(p,h,rho)-max(0.,p-h))
    assert abs(analytic-direct)<2.e-13
    assert abs(positive_hinge(p,h,0)-max(0.,p-h))<1.e-14
    assert abs(positive_hinge(p,h,1)-p*(1-h))<1.e-14
    return dict(hinge=h,rho=rho,analytic=analytic,adaptive=direct,error=analytic-direct)

if __name__=="__main__":
    print(json.dumps(dict(quadrature=test_phi2(),frontier=test_report(),switch=test_envelope()),indent=2))
