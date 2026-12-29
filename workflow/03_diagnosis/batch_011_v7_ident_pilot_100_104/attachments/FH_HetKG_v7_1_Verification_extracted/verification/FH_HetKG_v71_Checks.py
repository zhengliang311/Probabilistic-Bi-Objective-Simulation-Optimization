"""Round 11 reproducible checks against pinned v7. No simulator calls.
Run python -B FH_HetKG_v71_Checks.py /path/to/checkout. Standalone.
"""
import sys,os,hashlib,json,math,csv,itertools
from pathlib import Path
from statistics import mean
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
if not __debug__:raise RuntimeError('Run with assertions enabled')
import numpy as np
from scipy.special import ndtr
from scipy.integrate import quad
root=Path(sys.argv[1]).resolve()
p=root/'s_hetmoo_2026'
cl=p/'cluster/fh_hetkg_v7_dev_20261227'
wf=root/'workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/hpc_summary'
def read(f):return json.loads(f.read_bytes())
M=read(cl/'SOURCE_MANIFEST_SHA256.json')
S={k:v for k,v in M.items() if '/' in k}
assert len(S)==64
for k,v in S.items():assert hashlib.sha256((p/k).read_bytes()).hexdigest()==v,k
src={k:v for k,v in S.items() if k.startswith('s_hetmoo_v7/')}
assert len(src)==6 and hashlib.sha256(json.dumps(src,sort_keys=True,separators=(',',':')).encode()).hexdigest()==M['v7_source_sha256']=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'
sys.path.insert(0,str(p))
from s_hetmoo_v7 import allocation_v7 as a
def panel():
    cert=read(wf/'MERGE_CERT_v7_ident.json')
    assert cert['v7']['valid']==360 and cert['v7']['valid_receipts']==24 and cert['complete']
    assert cert['v7_source_sha256']==M['v7_source_sha256']
    items=read(cl/'manifests/ident_panel_360.json')['items']
    grid={(i['problem'],i['budget'],i['method'],i['seed']) for i in items}
    cells=sorted({i[:2] for i in grid}); methods={i[2] for i in grid}
    assert len(cells)==9 and len(methods)==8 and len(grid)==len(items)==360
    assert grid=={(*k,m,s) for k in cells for m in methods for s in range(100,105)}
    f=wf/'v7_ident_with_frozen_summary.csv'
    rows=list(csv.DictReader(f.open(encoding='utf-8-sig')))
    data={(r['problem'],int(r['budget']),r['method']):r for r in rows}
    assert len(data)==len(rows)==126 and all(r['n_seeds']=='5' for r in rows)
    full='FH-HetKG'; single=full+'-SingleH'
    def stat(name,key,cell):return float(data[*cell,name][key+'_mean'])
    times={m:{s:mean(stat(m,s,k) for k in cells if k[1]==800)
              for s in ['wall_time_sec','candidate_pred_sec','allocation_sec','rebuild_sec','online_update_sec']}
           for m in [full,single,full+'-Commit',full+'-Gauss']}
    def wins(i,j):
        d=np.array([[stat(i,q,k)-stat(j,q,k) for q in ['hv','u_beta','cvr']] for k in cells])
        h,u,c=(d*[1,1,-1]>0).T
        return [int(z.sum()) for z in [h,u,c,h&u,h&u&c]]
    assert wins(single,full)==[7,4,2,4,2]
    return dict(verified_files=len(S),cells=len(cells),methods=sorted(methods),times=times,
                columns=['HV','U','lower CVR','HV and U','all strict'],
                single_vs_full=wins(single,full),full_vs_parent=wins(full,'SHetKG'),
                single_vs_parent=wins(single,'SHetKG'),gates=cert['gates'])
def gaussian_area():
    rng=np.random.default_rng(113); maxdiff=0.; tests=0
    for k in (1,2,5,12):
        F=np.column_stack((np.sort(rng.uniform(.1,.9,k)),np.sort(rng.uniform(.1,.9,k))[::-1]))
        v=rng.uniform(.005,.5,(k,2))
        for nulls in ((),(0,),(1,),(0,1)):
            nv=rng.random((k,2));nv[:,nulls]=0
            sd=a._sd(v,nv,np.arange(1,9))
            val=a._area(F,sd,F,np.arange(k))
            for j in range(k):
                explicit=a._area(F[j:j+1],sd[j:j+1],np.delete(F,j,0))
                maxdiff=max(maxdiff,float(np.max(np.abs(val[j]-explicit))))
                tests+=8
            if nulls:assert np.allclose(sd[:,:,nulls],np.sqrt(v[:,None,nulls]))
            assert np.min(np.diff(val,axis=1))>-2.e-13
    assert maxdiff<2.e-13
    # Numerical integral of the deterministic-coordinate reveal.
    sd=a._sd(np.array([[.04,.09]]),np.array([[0.,.4]]),np.arange(1,9))
    val=a._area(np.array([[1.,.9]]),sd,np.empty((0,2)))[0]
    def pos(g,s):return quad(lambda z:(g-s*z)*math.exp(-z*z/2)/math.sqrt(2*math.pi),-np.inf,g/s)[0]
    num=[pos(0.,s)*pos(.1,t) for s,t in sd[0]]
    assert max(abs(val-num))<1.e-12
    return dict(deletions=tests,max_error=maxdiff,mixed_area=val.tolist())
def filtration():
    # alpha=.05, beta=.25, fresh f1 ~ N(1,1), f2=0, first noise=0.
    # Rows are conditional categorical laws given feasible and infeasible types.
    K=np.array([[.025,.225,.375,.375],[.075,.675,.125,.125]])
    assert np.allclose(K.sum(1),1.) and K[0,0]<.05<K[1,0]
    # P(good)=.5. After a good bin pi=.75. After two good bins pi=.9.
    good=K[:,2:].sum(1)
    pi=good[0]/good.sum()
    p2=good[0]**2/(good@good)
    c=(pi*good[0]+(1-pi)*good[1])*max(0.,(p2-.75)/.25)
    assert abs(c-.375)<1e-13
    d=.2;phi=lambda z:math.exp(-z*z/2)/math.sqrt(2*math.pi)
    constrained=.5*d+.5*max(d,c*phi(0))
    signo=.75*d+.25*max(d,2*c*phi(0))
    raw=d+.5*(c*phi(d/c)-d*ndtr(-d/c))
    integral=.5*d+.5*quad(lambda z:max(d,c*z)*phi(z),-np.inf,np.inf,points=None)[0]
    assert abs(raw-integral)<1e-8 and raw>signo>constrained
    return dict(constraint_only=constrained,first_sign=signo,full_objective=raw)
def stopping():
    rng=np.random.default_rng(104); worst=0.; max_lp=0.
    # Conditional value exact on the counts. Check both horizons, not new GP fits.
    for H in [8,16]:
        g=a.COUNT_GRIDS[8];assert len(g.t)==495
        pri=np.array([.62,.38]); bins=np.array([[.025,.225,.375,.375],[.075,.675,.125,.125]])
        quasi=pri[:,None]*np.exp(np.log(bins)@g.N.T)
        prob=quasi/quasi.sum(0)
        trans=prob.T@bins
        R=np.maximum((prob[0]-.75)/.25,0.)
        reward=R*(1+g.t/10)
        # Exact finite tree and one-probe policy.
        f=np.column_stack((np.zeros(5),rng.uniform(0,.35,(5,8))))
        exact=np.array([a.portfolio(f[:,:min(8,c)+1],c)[0] if c else 0. for c in range(H+1)])
        relaxed=np.r_[0.,a._segments(f,H)[0][:H].cumsum()]
        def solve(outside):
            W=reward.copy()
            force=np.zeros((len(W),9))
            force[np.arange(len(W)),g.t]=reward+outside[H-g.t]
            for layer in g.layers[-2:0:-1]:
                c=H-int(g.t[layer[0]]); probs=trans[layer]; kids=g.CHILD[layer]
                W[layer]=np.maximum(reward[layer],(probs*W[kids]).sum(1)-(outside[c]-outside[c-1]))
                t=int(g.t[layer[0]])
                force[layer,t+1:]=np.einsum('ik,ikb->ib',probs,force[kids,t+1:])
            Q=outside[H-1]+trans[0]@W[g.CHILD[0]]
            one=trans[0]@force[g.CHILD[0],1:].max(1)
            fixed=max(trans[0]@force[g.CHILD[0],1:])
            assert Q+1e-12>=one and one+1e-12>=fixed
            return float(Q)
        def ordered(t,w):
            pr=w/w.sum();stop=(1+t/10)*max(0,(pr[0]-.75)/.25)+exact[H-t]
            if t==8:return stop
            cont=sum((pr@bins[:,i])*ordered(t+1,w*bins[:,i]) for i in range(4))
            return max(stop,cont) if t else cont
        q=solve(exact);hi=solve(relaxed)
        worst=max(worst,abs(ordered(0,pri)-q));max_lp=max(max_lp,hi-q)
        assert -1e-12<=hi-q<=(relaxed-exact).max()+1e-12
    assert worst<1e-12
    curve=np.zeros((1,9));curve[0,-1]=1.
    assert [a.portfolio(curve,c)[0] for c in range(1,8)]==[0.]*7
    assert [a.portfolio(curve,c)[0] for c in range(8,16)]==[1.]*8
    return dict(worst_tree_error=worst,max_lp_gap=max_lp,states=495,nodes=87381)
def signs():
    if not Path(__file__).with_name('Hybrid71.py').exists():return 'optional module absent'
    import Hybrid71 as m
    m.setup(root)
    worst=0.
    for g,rho in itertools.product((-.35,0.,.17,.9),(.0,.2,.8,.999,1.)):
        s=.4
        lo,hi=m.sign_parts(np.array(g),np.array(s),np.array(s*rho))
        t=np.sqrt(max(0,1-rho**2))
        def fun(z):
            w=ndtr(-z*rho/t) if t else float(z<=0)
            return 2*(g-s*z)*math.exp(-z*z/2)/math.sqrt(2*math.pi)*w
        val=quad(fun,-np.inf,min(0,g/s),epsabs=1e-13)[0]
        if g>0:val+=quad(fun,0,g/s,epsabs=1e-13)[0]
        worst=max(worst,abs(float(lo)-val))
    assert worst<1e-10
    return dict(max_abs=worst)
print(json.dumps(dict(source=M['v7_source_sha256'],panel=panel(),area=gaussian_area(),
                      stopping=stopping(),filtration=filtration(),signs=signs()),indent=2))

