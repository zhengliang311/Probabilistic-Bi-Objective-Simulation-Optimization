"""Linux replay. Never calls main(), prepare(), execute(), or any Part 3 task."""
from pathlib import Path
import os,sys,json,gzip,platform
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor, as_completed
folder=Path(os.environ.get('SCAP_ROOT','R26')).resolve()/'workflow/03_diagnosis'
sys.path.insert(0,str(next(folder.glob('batch_026*/exp_cont'))))
import run_part2_contq as P
import numpy as np
from threadpoolctl import threadpool_info
OUT=Path('r26data')
def dump(p,d):
    with (gzip.open(p,'wt') if p.suffix=='.gz' else p.open('w')) as stream:
        json.dump(d,stream,default=lambda x:x.tolist(),allow_nan=False,separators=(',',':'))
def watch(r,task):
    """Only wrap the pinned functions to record inputs, outputs, states and invariants."""
    Policy=r['Policy']
    aq=Policy.choose.__globals__
    Plan=aq['Plan']
    complete,compare,continuation,init=Plan.complete,Plan.compare,Plan.continuation,Plan.__init__
    choose,propose,optimize=Policy.choose,aq['proposals'],r['optimize']
    child=np.random.default_rng([task[3],1]).spawn(1)[0]
    states=[]
    def checked(self,H,prefix,*args):
        seq=complete(self,H,prefix,*args)
        assert list(prefix)==seq[:len(prefix)] and sum(1+int(h>=self.m) for h in seq)==H
        if prefix:states[-1]['forced'].append(list(seq))
        return seq
    def entering(self,a,model,var,snap,H,final):
        f,p,sol=snap
        states.append(dict(H=H,t=int(sum(a.n)),archive_p=p.copy(),report=sol.indices.copy(),forced=[]))
        return choose(self,a,model,var,snap,H,final)
    def pool(*args):
        x=propose(*args)
        # Store only zero-nuisance proposal coordinates in 5-D after the original call, as a read-only trace.
        if task[1]==1:states[-1]['pool_axis']=x[np.all(x[:,1:]==0,axis=1),0].copy()
        return x
    def capture(self,*args):
        init(self,*args)
        states[-1].update(p=args[8].copy(),f=self.f.copy(),paid=self.paid.copy(),label=self.label)
    def short(self,plan,rng,inc,X,H):
        z=deepcopy(rng).standard_normal((32,self.m))
        out=compare(self,plan,rng,inc,X,H)
        menu={plan[0]}
        for offset,gains in self.nominees:
            for paid in (False,True):
                idx=np.flatnonzero(self.paid==paid)
                if len(idx):menu.add(int(min(idx,key=lambda i:(-gains[i],tuple(X[i])))+offset))
        menu=sorted(menu,key=lambda h:(tuple(X[h%self.m]),1+h//self.m))
        assert len(menu)==len(out[1])
        states[-1].update(X=X.copy(),greedy=plan[0],short=out[0][0],menu=menu,kg=out[1],base=inc)
        # Draw-level consistency, using cloned normals after the decision.
        scores=[]
        for h in menu:
            cost=1+h//self.m
            k=min(2,H//cost)
            assert k>0
            v=self.kg([h]*k,np.vstack((z,-z)),inc)/(k*cost)
            pairs=(v[:32]+v[32:])/2
            scores.append([v.mean(),pairs.std(ddof=1)/np.sqrt(32),v.min(),v.max()])
        assert np.max(abs(np.array(scores)[:,0]-out[1]))<1.e-12
        states[-1]['short_mc']=scores
        states[-1]['parent_rng']=rng
        return out
    def long(self,a,H,rng):
        state=states[-1]
        parent=state.pop('parent_rng')
        before=parent.bit_generator.state
        assert child.bit_generator.state==rng.bit_generator.state
        h,d,tie=continuation(self,a,H,rng)
        assert child.bit_generator.state!=rng.bit_generator.state if d is not None and not tie else child.bit_generator.state==rng.bit_generator.state
        assert parent.bit_generator.state==before
        if d is not None and not tie:
            z=child.standard_normal((32,self.m))
            nc=np.vstack([z,-z])
            va,vb=(self.kg(t,nc,0.) for t in state['forced'])
            diff=vb-va
            assert float(diff.mean())==d
            state['cont_se']=float(((diff[:32]+diff[32:])/2).std(ddof=1)/np.sqrt(32))
        assert child.bit_generator.state==rng.bit_generator.state
        state.update(chosen=h,delta=d,tie=tie)
        return h,d,tie
    def record(*args):
        out=optimize(*args)
        acts=out['actions']
        optional=[a for a in acts if a['kind'] in ('open','repeat')]
        for a,q in zip(optional,states,strict=True):
            assert a['x']==q['X'][q['chosen']%len(q['X'])].tolist()
            assert a['step']==q['t'] and a['cost']==1+q['chosen']//len(q['X'])
        f,p=out['report_inputs'][-1]
        payload=dict(steps=states,actions=[{k:x[k] for k in ('x','cost','kind','site','step','y')} for x in acts],
                     f=f,p=p,reported=out['recommended_x'])
        dump(OUT/f'trace_{task[1]}_{task[3]}.json.gz',payload)
        return out
    Plan.complete,Plan.compare,Plan.continuation,Plan.__init__=checked,short,long,capture
    Policy.choose,aq['proposals'],r['optimize']=entering,pool,record
    return r
def run(task):
    assert task in P.PART2 and task[1] in (1,5) and task[2]=='Full' and 100<=task[3]<=104
    configure=P.configure
    P.configure=lambda *args:watch(configure(*args),task)
    try:row=P.run_one(task)
    finally:P.configure=configure
    dump(OUT/f'run_{task[1]}_{task[3]}.json',row)
    return (task,row['u_cov'],row['hv_disp'],row['audit']['cont_flips'])
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    loc,sha=P.manifest(P.sources_contq())
    assert sum(loc.values())==1100 and sha=='5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909'
    u,v=P.preflight()
    print(loc,sha,u,v,flush=True)
    dump(OUT/'preflight.json',dict(loc=loc,sha=sha,unit=u,invariance=v,python=platform.python_version(),linux=platform.platform(),
            numpy=np.__version__,scipy=P.scipy.__version__,blas=[{k:r.get(k) for k in ('internal_api','version','num_threads','architecture')} for r in threadpool_info()]))
    assert len(P.PART2)==len(set(P.PART2))==10
    with ProcessPoolExecutor(max_workers=4) as pool:
        for j in as_completed([pool.submit(run,t) for t in reversed(P.PART2)]):
            print(j.result(),flush=True)
