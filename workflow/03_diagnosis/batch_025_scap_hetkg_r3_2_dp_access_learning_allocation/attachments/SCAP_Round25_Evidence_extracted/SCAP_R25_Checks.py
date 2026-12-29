"""Linux in-memory checks against fd00c45 in SCAP_ROOT. Does not alter checkout."""
import hashlib,json,platform
from pathlib import Path
from Replay25 import A,C,D,J,R2,ROOT
import alternatives25 as policies
import numpy as np
import scipy
from scipy.special import ndtri
from threadpoolctl import threadpool_info
from itertools import product
def profile(files):
    return {"loc":sum(len(b.splitlines()) for b in files.values()),
            "sha256":hashlib.sha256(''.join(f's_hetmoo_scap/{f}:{hashlib.sha256(files[f]).hexdigest()}\n' for f in sorted(files)).encode()).hexdigest()}
def main():
    files={f.name:f.read_bytes() for f in C.CORE.glob("*.py") if not f.name.startswith('test')}
    old=profile(files)
    assert old==dict(loc=1099,sha256="c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2")
    lean=(C.CORE/"lean/SCAPTheorems.lean").read_bytes()
    assert lean.count(b"#print axioms ")==16
    assert hashlib.sha256(lean).hexdigest()=="23a9f48b5c09d4e31e357d95d73664d008cc67edfc6a2c02dcfe2dfa68e4b813"
    report=dict(python=platform.python_version(),os=platform.platform(),numpy=np.__version__,scipy=scipy.__version__,
                numerical_libraries=[{k:r.get(k) for k in ('prefix','version','architecture','num_threads')} for r in threadpool_info()],
                base=old,lean_source_sha256=hashlib.sha256(lean).hexdigest(),arms={})
    methods={'c32':(lambda a,b=False:R2.configure_r2('DP4c_Union_K2',b),lambda:R2.sources_r2('DP4c_Union_K2')),
             'c64':(A.configure_64,A.sources_64),'j64':(J.configure_split,J.sources_split)}
    for arm in ('alt','streams','funded','bridge','h32','label32','label64','upside64'):
        methods[arm]=(policies.build,lambda a=arm:policies.source(a))
    for arm,(config,getsrc) in methods.items():
        C.configure=config
        inv=C.invariance(arm)
        assert inv['passed']
        src=getsrc()
        m=profile(dict(files,**{Path(k.__file__).name:s.encode() for k,s in src.items()}))
        assert m['loc']<=1100 or arm=='j64' and m['loc']==1102
        R=config(arm)
        gl=R["Policy"].choose.__globals__
        Plan=gl["Plan"]
        checked=overshoots=0
        for paid, H in product(([True,False,True], [False]*3, [True]*3), range(1,7)):
            # The label challenger is defined on post-initialization slates with at least one paid design.
            if arm.startswith("label") and not any(paid):continue
            f=np.array([[.0,.55],[.18,.4],[.42,.1]])
            p=np.array([.63,.748,.96])
            paid=np.asarray(paid)
            n=3
            rng=np.random.default_rng(100)
            args=(f,paid,-ndtri(p)*np.sqrt(1.25),np.ones(n),np.eye(n),np.eye(n),np.ones(n)*.5,rng,p)
            opt=Plan(*args)
            seq,gap=opt.greedy(H)
            billed=[]
            original=opt.kg
            def observe(actions,normals,base):
                billed.append(sum(1+j//n for j in actions))
                return original(actions,normals,base)
            opt.kg=observe
            args=[seq,rng,opt.base,np.arange(3)[:,None]]
            if arm!='c32':args.append(H)
            run,values,flip=opt.compare(*args)
            assert len(run)==1 and 1+run[0]//n<=H and np.all(np.isfinite(values))
            overshoots+=sum(t>H for t in billed)
            checked+=len(billed)
            if arm.startswith(('upside','label')):
                vals=[]
                paid_ids=np.flatnonzero(paid)
                sol=D.solve(f[paid],p[paid])
                for i in paid_ids:
                    u=p.copy()
                    u[i]=1.
                    hi=D.solve(f[paid],u[paid]).value
                    u[i]=0.
                    lo=D.solve(f[paid],u[paid]).value
                    if i not in paid_ids[sol.indices]:
                        assert abs(lo-sol.value)<1.e-12
                        vals.append(((hi if arm.startswith('upside') else p[i]*hi+(1-p[i])*lo)-sol.value,i))
                prize=max([a for a,_ in vals]+[0.])
                assert ((prize<=1.e-12 and opt.label is None) or
                        any(i==opt.label and abs(prize-x)<1.e-12 for x,i in vals))
        assert (overshoots>0)==(arm=='c32')
        report['arms'][arm]=dict(**m,invariance=inv,scored=checked,over_budget_forecasts=overshoots)
    print(json.dumps(report,default=lambda x:x.tolist(),allow_nan=False,indent=1))
if __name__=='__main__':main()
