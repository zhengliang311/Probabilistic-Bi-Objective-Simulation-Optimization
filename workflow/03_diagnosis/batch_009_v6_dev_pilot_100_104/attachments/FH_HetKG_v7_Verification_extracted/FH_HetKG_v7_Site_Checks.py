"""Synthetic site-level diagnostics only, no pilot or simulator.
Run with python -B FH_HetKG_v7_Site_Checks.py /path/to/repo.
These positive-definite states are constructed witnesses, not claims of pilot frequency.
"""
import sys, json, hashlib
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from scipy.special import ndtr,ndtri
from scipy.integrate import quad
if not __debug__: raise RuntimeError('Assertions required')
sys.dont_write_bytecode=True
base=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
manifest=json.loads((base/'cluster/fh_hetkg_v6_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
assert manifest['v6_source_sha256']=='7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018'
for f in (base/'s_hetmoo_v6').glob('*.py'):
    assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest[f.relative_to(base).as_posix()]
sys.path.insert(0,str(base))
from s_hetmoo_v6 import surrogate_v6 as s,allocation_v6 as a
za=ndtri(.05)
def check_site(m,v,hvar,obs):
    B=np.ones((1,1))
    design=B,np.zeros(1),B,slice(1)
    state=s.State(NS(A=B,coef=np.zeros(1),cov=np.array([[hvar]]),field=None),
                  B,design[1],np.array([np.exp(s.link(0.))/v]),np.array([m]),None,None,NS())
    local=state.local(design)
    def admission(row):
        mu,h,V=row[:3]
        normal=1/np.sqrt(2*np.pi)
        def integrand(z):
            sig=np.exp(.5*s.link(h[0]+np.sqrt(V[0,1,1])*z))
            return ndtr((za*sig-mu[0])/np.sqrt(V[0,0,0]))*normal*np.exp(-.5*z*z)
        direct,error=quad(integrand,-12,12,epsabs=1e-12,epsrel=1e-12,points=[0.])
        assert error < 1e-10
        code=s.chance_and_event_probability(mu,h,V,state.theta,0.,za)[0][0]
        return float(code),direct
    pi,pre_integral=admission(local)
    J,g=s.observation_info(state,*local[:3],0.,za)
    rho=a.resolution(local[2],J,g,0.,[1])[0,0]
    z=ndtri(1-s.predict_cdf_at_value(state,local,obs,0.,za))
    projected=ndtr((ndtri(pi)+rho*z)/np.sqrt(1.-rho*rho))
    assert s.assimilate(state,local,0,obs,0.,za)==1.
    post,post_integral=admission(state.local(design))
    return dict(m=m,v=v,hvar=hvar,obs=obs,before_code=pi,before_integral=pre_integral,
                projected_after=float(projected),delivered_after=post,delivered_integral=post_integral)
site=check_site(-1.8,.01,.6,-3.8)
alias=check_site(-2.1,.01,.6,-4.1)
assert site['projected_after']>.9 and site['delivered_after']<.3
assert alias['before_code']>.75 and alias['before_integral']<.75
# At the conditional Gaussian null with fixed scale, compare the scores
# over the marginal distribution N(m,v+sigma^2), not the fitted h mixture.
ratio=4.
sd=np.exp(.5*s.link(0.))
dh=s.link_deriv(0.)
v=ratio*sd*sd
yy=sd*np.sqrt(1+ratio)*s.GH
score_joint=s.GW@np.array([s.conditional_score(y,0.,0.,np.zeros(2),0.,za)[1] for y in yy])
f=1/(1+ratio)
score_gauss=s.GW@(.5*((yy/sd)**2*f-1)*f*dh)
assert abs(score_joint-.5*ratio*dh)<1e-10 and abs(score_gauss)<1e-12
b=8
V=np.eye(b)*sd*sd+np.ones((b,b))*v
A=np.linalg.solve(V,np.eye(b)*sd*sd*dh)
exact=.5*np.trace(A@A)
assert abs(exact-.5*dh*dh*((b-1)+(1+b*ratio)**(-2)))<1e-11
report=dict(nonmonotone_site=site,quadrature_crossing=alias,
            gaussian_limit=dict(v_over_noise=ratio,expected_joint_scale_score=score_joint,
            expected_gaussian_scale_score=score_gauss,b=b,block_scale_information=exact,
            frozen_bJ_scale_information=.5*b*f*f*dh*dh))
print(json.dumps(report,indent=2,allow_nan=False))
