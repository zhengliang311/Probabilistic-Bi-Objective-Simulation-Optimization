"""Check three v7 P1-E witnesses with reciprocal analytic-offset quadrature, and P1-A.
Run python -B V71_Admission_Checks.py /path/to/repo  at edd602c.
Special-purpose diagonal covariance checks only. No simulator calls.
"""
import os,sys,json,hashlib
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
sys.dont_write_bytecode=True
if not __debug__:raise RuntimeError('Assertions required')
import numpy as np
from scipy.special import roots_hermitenorm,ndtr,ndtri
proj=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
src=json.loads((proj/'cluster/fh_hetkg_v7_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
assert src['v7_source_sha256']=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'
f=proj/'s_hetmoo_v7/surrogate_v7.py'
assert hashlib.sha256(f.read_bytes()).hexdigest()==src[f.relative_to(proj).as_posix()]
sys.path.insert(0,str(proj))
from s_hetmoo_v7 import surrogate_v7 as gp
za=ndtri(.05)
lam=.70
def reciprocal(mu,var,n):
    x,w=roots_hermitenorm(n)
    w=w/w.sum()
    sm,sh,sa,sk=np.sqrt(var)
    z=(mu+sm*x[:,None])/np.exp(.5*gp.link(sh*x[None,:]))
    q=(.05-(1.-lam)*ndtr(z))/lam
    cut=ndtri(np.clip(q,0.,1.))-za
    g=(cut[...,None]-np.exp(.5*sk*x)*(z[...,None]-za))/sa
    return w@((ndtr(g)@w)@w)
ans=[]
for name,mu,var,ref in [
  ('N',-2.0275732,[1e-8,.04,.49,.25],.750001101),
  ('D',-2.0238895,[0,.04,.49,.25],.748138298),
  ('P',-1.9568244,[.0009,.0049,.36,.04],.749593253)]:
    actual=float(np.exp(gp._admission(np.array([mu]),np.zeros(1),np.diag(var)[None],(0.,0.),0.,za,lam)[0][0]))
    vals=[float(reciprocal(mu,var,n)) for n in [32,64,96]]
    assert abs(vals[-1]-ref)<2e-8 and abs(vals[-2]-vals[-1])<1e-8
    assert (actual>=.75)!=(vals[-1]>=.75)
    ans.append(dict(case=name,v7=actual,reciprocal_32_64_96=vals))
h=0.;s=np.exp(gp.link(h));v=4*s;g=gp.link_deriv(h);online=0.;blocks=[]
for b in range(1,9):
    vp=1/(1/v+(b-1)/s)
    online+=.5*(g*s/(s+vp))**2
    C=s*np.eye(b)+v*np.ones((b,b))
    T=np.linalg.solve(C,s*g*np.eye(b))
    dense=.5*np.trace(T@T)
    formula=gp.block_scale_information_gaussian(h,v,b)
    assert abs(formula-dense)<1e-13
    if b in (1,2,8):blocks.append(dict(b=b,v7_frozen_sequential=online,dense=dense,formula=formula))
assert abs(blocks[-1]['v7_frozen_sequential']-2.144100288032)<1e-11
print(json.dumps(dict(admission=ans,gaussian_information=blocks),indent=2,allow_nan=False))
