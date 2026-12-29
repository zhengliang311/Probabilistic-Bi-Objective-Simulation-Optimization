"""Passive development replay, one process per case and seed. No OOS."""
import os,sys
from pathlib import Path
import json,hashlib,copy
from dataclasses import replace
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np,scipy
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7_1 import runner_v7_1 as r,optimizer_v7_1 as o,allocation_v7_1 as a
assert r.V71_SOURCE_SHA256=='3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134'
case,seed=sys.argv[2],int(sys.argv[3]);r.check_seed(seed)
name={'ED':'ED-Staff-24','MG':'Microgrid-BESS-24','RZ':'Het-RZDT2','SK':'HD-Skewed-20'}[case]
B=int(sys.argv[4]) if len(sys.argv)>4 else 300
assert B in (300,500,800)
p=r._build_problem(name)
old=o._openings
counter=0
rows=[]
def watch(p,cfg,models,existing,admitted,X,axes,index,ref,h,scale,rng,mark,review):
    global counter
    counter+=1
    if (counter-1)%12 or h!=8:
        return old(p,cfg,models,existing,admitted,X,axes,index,ref,h,scale,rng,mark,review)
    # Record the current fast pool and cloned pre-draw RNG. No alternative actions are executed.
    clone=copy.deepcopy(rng)
    if review is None:review={}
    seen=[]
    def save(stage,x):
        seen.append(x.copy())
        mark(stage,x)
    orig=old(p,cfg,models,existing,admitted,X,axes,index,ref,h,scale,rng,save,review)
    if not seen:return orig
    pool=seen[0];ids=review['selected']; fast=review['moments'][0]
    assert np.array_equal(pool[ids],orig[0])
    exact=a.predict_menu(moments=review['moments'])
    front=existing[0][admitted]
    def rank(opt):
        logs,tie=a.opening_curves(opt,front,h,cfg.beta_risk,cfg.alloc_mode,True,scale,log_empty=True)
        return (logs,tie),np.lexsort((tie,-logs.max(1)))
    curves,ip=rank(exact); cg,fp=rank(fast)
    n=cfg.n_candidates
    def top_init(curves):
        gains,t=curves
        return np.lexsort((t[:n],-gains[:n].max(1)))[:4]
    A=set(top_init(curves));D=set(top_init(cg))
    parents=o._parents(existing,admitted,scale,cfg.beta_risk,h)
    def protect(pool,ex):
        ext=ex[0].argmin(0)
        dis=o.cdist(p.normalize(pool),p.normalize(X[parents]),'sqeuclidean').min(1)
        dis[ext]=-np.inf
        remote=np.argsort(-dis)[:max(2,len(pool)//4)]
        return np.r_[ext,remote[np.argsort(-ex[1][remote].sum(1))[:2]]]
    protected=protect(pool,exact)
    def calc(P,E,C,R,S=None):
        if S is not None:
            P=P[S];E=tuple(v[S] for v in E); C=tuple(v[S] for v in C); R=np.arange(len(P))
        t=a.build_tables(h,h,existing,E,admitted,cfg.beta_risk,True,False,scale,R,C,(X,pool if P is pool else P),ref)
        def act(pl):
            return dict(x=[int(k) for k in t.keys[pl.job]] if np.isfinite(pl.log_Q) else None,
                        kind=t.indices[pl.job][0],value=pl.Q_value,static=pl.F_static,
                        logq=float(pl.log_Q) if np.isfinite(pl.log_Q) else None)
        z=act(a.stopping_plan(t,h))
        return dict(**z,n=len(t.G),open=sum(typ=='open' for typ,i in t.indices)),t
    base,t=calc(orig[0],orig[1],orig[2],orig[3])
    commit=a.stopping_plan(t,h,'commit')
    sign=a.first_sign_plan(t,h)
    def key(t,pl):return [int(k) for k in t.keys[pl.job]] if np.isfinite(pl.log_Q) else None
    exactids=np.unique(np.r_[protected,np.argsort(-curves[0],axis=0,kind='stable')[:h+2].ravel()])
    exactsep,_=calc(pool,exact,curves,protected,exactids)
    joint,_=calc(pool,exact,curves,protected)
    # Full joint screening with exact polish seeds, from identical initial candidates.
    J=old(p,replace(cfg,screen_mode='joint'),models,existing,admitted,X,axes,index,ref,h,scale,clone)
    assert np.array_equal(pool[:n],J[0][:n]) and clone.bit_generator.state==rng.bit_generator.state
    alljoint,_=calc(*J[:4])
    rows.append(dict(i=counter,lam=float(models[2].active_state.lam),pool=len(pool),
           exact_top1_in_retained=bool(ip[0] in ids),top4_overlap=len(A&D),exact_set_recall=len(set(exactids)&set(ids))/len(exactids),
           polish_pool_changed=not np.array_equal(pool,J[0]),base=base,exactsep=exactsep,joint=joint,alljoint=alljoint,
           commit=key(t,commit),sign=key(t,sign),sign_value=sign.Q_value))
    return orig
o._openings=watch
out=o.FHHetKGOptimizer(p,o.FHHetKGConfig(total_budget=B)).run(seed)
jobs=out.extra['per_decision']
assert counter==len(jobs)
for z in rows:
    j=jobs[z['i']-1]
    assert z['base']['x']==(None if j['exploration_tie'] else j['x'])
    z['step']=j['step']
def tally(X):
    return dict(n=len(X),delivered=sum(j['delivered'] for j in X),one=sum(j['delivered']==1 for j in X),
         released=sum(j['released'] for j in X),static_unfunded=sum(j['static_block']==0 for j in X),
         premium=sum(j['Q_value']>j['F_static']*(1+1e-10) for j in X))
print(json.dumps(dict(case=case,B=B,seed=seed,numpy=np.__version__,scipy=scipy.__version__,unique=out.n_unique_designs,
      path=hashlib.sha256(json.dumps([(j['x'],j['delivered']) for j in jobs]).encode()).hexdigest(),
      tracked=out.extra['prescreen_audit'],rows=rows,summary={k:tally([j for j in jobs if j['kind']==k]) for k in ('open','replicate')}),allow_nan=False))

