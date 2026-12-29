"""Reconstruct ED and RZDT2 objective-one prefixes and inspect constrained REML endpoints.

Run python -B FH_HetKG_v71_Kernel.py /path/to/repo [--replay ED|RZ].
Replay ED uses development seed 102 at 300 calls and RZ uses seed 101 at
800. Neither branch performs OOS evaluation or writes into the checkout.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import platform
import sys
from unittest.mock import patch

for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[k]='1'
sys.dont_write_bytecode=True
import numpy as np
import scipy
from scipy.linalg import cho_solve

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('root',type=Path)
parser.add_argument('--replay',choices=('ED','RZ'))
args=parser.parse_args()
root=args.root.resolve()/'s_hetmoo_2026'
src={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
     for p in (root/'s_hetmoo_v7').glob('*.py')}
digest=hashlib.sha256(json.dumps(src,sort_keys=True,separators=(',',':')).encode()).hexdigest()
if digest!='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51':
    raise RuntimeError('Pinned v7 source required.')
sys.path.insert(0,str(root))
from s_hetmoo_v7 import surrogate_v7 as gp, optimizer_v7 as opt
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from benchmarks.synthetic_suite import build_synthetic_suite

problems={'ED':EDStaffing24Problem(), 'RZ':build_synthetic_suite()['Het-RZDT2']}

def prefix(p,seed):
    sim,rng,_=map(np.random.default_rng,np.random.SeedSequence(seed).spawn(3))
    proj=gp.projection_lattice(p)
    initial=opt._initial(p,opt.FHHetKGConfig(total_budget=800),rng,proj)
    n=np.zeros(len(initial))
    mean,sse=np.zeros((2,len(n)))
    X=np.zeros_like(initial)
    index={}
    for x in initial:
        i=index.setdefault(x.tobytes(),len(index))
        X[i]=x
        y=p.simulate(x,sim)[0]
        n[i]+=1
        diff=y-mean[i]
        mean[i]+=diff/n[i]
        sse[i]+=diff*(y-mean[i])
    m=len(index)
    return p.normalize(X[:m]),n[:m],mean[:m],sse[:m],proj

def describe(G):
    info=G.ard_history[-1]
    ph=info['phases']
    return dict(m=G.m,basis=G.basis,source=info['source'],phi_ratio=float(np.ptp(G.phi)/G.phi.min()+1),
                linear_loss=ph['linear']['objective'],matern_loss=ph['matern']['objective'],
                mixed_loss=ph['ard']['objective'],mixed_pg=ph['ard']['projected_gradient'],
                mixed_weight=ph['ard']['weight'],mixed_pass=ph['ard']['qualified'])

def projected_weight_gradient(model,U,n):
    """Dense independent one-sided derivative at selected w=0. Fixed fitted pivots."""
    if model.params[1]!=0:
        return None
    X=gp.transform_basis(U,model.basis)-model.center
    m,d=X.shape
    A=np.exp(model.params[0])
    B=model.B[:m,1:]
    diag=model.d[:m]
    R=B@B.T+np.diag(diag-(0 if model.deterministic else 1e-10))
    C=R+np.diag(np.full(m,1e-10) if model.deterministic else
                 1e-10+np.exp(gp.link(model.level))/n)
    V=cho_solve((np.linalg.cholesky(C),True),np.eye(m))
    v=V.sum(1)
    P=V-np.outer(v,v)/v.sum()
    a=P@((model.values[:m]-model.offset)/model.unit)
    return float(.5*np.sum((P-np.outer(a,a))*(A*(X@X.T)/(d*model.c)-R)))

def summarize(code,seed):
    U,n,y,sse,proj=prefix(problems[code],seed)
    G=gp.ResponseGP('box',proj_U=proj)
    G.fit(U,n,y,sse)
    X=U-G.center
    Y=(y-G.offset)/G.unit
    miss=Y-X@np.linalg.lstsq(X,Y,rcond=None)[0]
    return dict(problem=code,seed=seed,off_span_rss=float(miss@miss),**describe(G))

def replay(code):
    seed,B={'ED':(102,300),'RZ':(101,800)}[code]
    original=gp.ResponseGP.fit
    rows=[]
    def observe(G,U,n,*args,**kwargs):
        result=original(G,U,n,*args,**kwargs)
        # The optimizer invokes the three fits for each bank in response order.
        if observe.counter%3==0:
            rows.append(dict(**describe(G),inward_derivative=projected_weight_gradient(G,U,n)))
        observe.counter+=1
        return result
    observe.counter=0
    with patch.object(gp.ResponseGP,'fit',observe):
        res=opt.FHHetKGOptimizer(problems[code],opt.FHHetKGConfig(total_budget=B)).run(seed)
    return dict(problem=code,budget=B,seed=seed,unique=res.n_unique_designs,first_response=rows)

out=replay(args.replay) if args.replay else [summarize(code,s) for code in problems for s in range(100,105)]
print(json.dumps(dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                      digest=digest,results=out),indent=2,allow_nan=False))
