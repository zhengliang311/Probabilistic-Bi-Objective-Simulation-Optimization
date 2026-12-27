"""FH-HetKG v5 audit and v6 algebraic witnesses. From a checkout of d6aa563:
    python -B FH_HetKG_v6_Checks.py /path/to/repo
Optional instrumented, local v5 dev replays (ED 103 or Microgrid 101,103,104 only):
    python -B FH_HetKG_v6_Checks.py /path/to/repo --replay ED 103
    python -B FH_HetKG_v6_Checks.py /path/to/repo --replay MG 101
NumPy, SciPy and threadpoolctl. No OOS evaluation, file writes or v6 performance claims.
"""
import os, sys, json, csv, hashlib, itertools
from pathlib import Path
from collections import Counter
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
sys.dont_write_bytecode=True
if not __debug__:
    raise ValueError("Please run with assertions enabled")
import numpy as np
from scipy.special import ndtr, ndtri, expit, logit
from scipy.optimize import brentq, linprog
from scipy.integrate import quad
from threadpoolctl import threadpool_limits
root=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
proj=root/'s_hetmoo_2026'
batch=root/'workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/hpc_summary'
build=proj/'cluster/fh_hetkg_v5_dev_20261227'
sys.path.insert(0,str(proj))
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
source=read(build/'SOURCE_MANIFEST_SHA256.json')
py={f.relative_to(proj).as_posix():sha(f) for f in (proj/'s_hetmoo_v5').glob('*.py')}
assert len(py)==6 and all(source[k]==v for k,v in py.items())
digest=hashlib.sha256(json.dumps(py,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert digest==source['v5_source_sha256']=='06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b'
assert sha(proj/'s_hetmoo_v3/fh_chv_kg.py')==source['s_hetmoo_v3/fh_chv_kg.py']
from s_hetmoo_v5 import allocation_v5 as a, optimizer_v5 as o, surrogate_v5 as s
for mod in (a,o,s):
    assert Path(mod.__file__).resolve().parent==proj/'s_hetmoo_v5'

def replay(case,seed):
    """Observe the actual policy. Counterfactual scores do not enter decisions."""
    assert (case,seed) in [('ED',103),('MG',101),('MG',103),('MG',104)]
    for k in ('benchmarks/synthetic_suite.py','engineering_cases/ed_staffing_24.py',
              'engineering_cases/microgrid_bess_24.py','phase0_tan_errata/problems.py',
              'data/caiso_2024/caiso_2024_hourly_sp15.csv'):
        assert sha(proj/k)==source[k]
    from engineering_cases.ed_staffing_24 import EDStaffing24Problem
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
    problem=EDStaffing24Problem() if case=='ED' else MicrogridBESS24Problem()
    cfg=o.FHHetKGConfig(total_budget=800)
    fn=o.whole_block_plan
    rows=[]
    def observe(*args,**kwargs):
        action=fn(*args,**kwargs)
        H,ex,new,admitted=args[:4]
        if not len(admitted):
            f,pi=ex[0],ex[3]
            inside=(f<1.).all(1)
            h=min(8,H)
            # Re-price v5's exact same pool over b=1..h, without altering its trajectory.
            # With empty front the two following expressions reproduce v5's gain formulas.
            b=np.arange(1,h+1)
            area=a._areas(new,np.empty((0,2)),b)[0]
            E=a.option_value(area,new[4][:,None],a._rho(new,b))
            K=a.repeat_curves(ex,[],H)[0][inside]
            G=np.vstack((E,K))
            ids=np.unique(np.argsort(-G,axis=0,kind='stable')[:h])
            C=np.column_stack((np.zeros(len(ids)),G[ids]))
            value,blocks,loss,price,gap=a.portfolio(C,h)
            opening=ids<len(E)
            funded_repeat=bool((blocks[~opening]>0).any())
            both=funded_repeat and bool((blocks[opening]>0).any())
            rows.append((inside.sum(),pi[inside].max(initial=0),len(f),h,funded_repeat,both,
                         E[:,0].max(),K.max(initial=0.),action.block))
        return action
    o.whole_block_plan=observe
    try:
        r=o.FHHetKGOptimizer(problem,cfg).run(seed)
    finally:
        o.whole_block_plan=fn
    R=np.array(rows).reshape(-1,9)
    output=dict(case=case,seed=seed,eligible_at=r.extra['first_eligible_step'],
                nrep=r.n_seq_replicate+6,final_neligible=r.extra['n_eligible'],
                n_empty_reviews=len(R),in_box=int((R[:,0]>0).sum()),
                no_box=int((R[:,0]==0).sum()),median_in_box=float(np.median(R[:,0])),
                max_p_in_box=float(R[:,1].max(initial=0.)),first=rows[0][:4] if rows else None,
                positive_repeat=int((R[:,7]>0).sum()),
                repeat_beats_best_single_open=int((R[:,7]>R[:,6]).sum()),
                repeat_funded=int(R[:,4].sum()),both_funded=int(R[:,5].sum()),
                h8=int((R[:,3]==8).sum()),actual_ones=int((R[:,8]==1).sum()))
    print(json.dumps(output,default=float),flush=True)
if '--replay' in sys.argv:
    with threadpool_limits(limits=1):
        replay(sys.argv[3],int(sys.argv[4]))
    sys.exit(0)


def reports():
    cert=read(batch/'MERGE_CERT_v5_dev.json')
    panel=read(build/'manifests/dev_panel_705.json')
    assert digest==cert['v5_source_sha256']==panel['v5_source_sha256']
    assert cert['valid']==cert['expected']==1215 and cert['complete']
    assert cert['dev_seeds']==list(range(100,105))
    for tag,n,r in [('v5',705,45),('frozen',510,56)]:
        v=cert[tag]
        assert v['found']==v['expected']==v['valid']==n and v['valid_receipts']==v['required_receipts']==r
    assert Counter(i['seed'] for i in panel['items'])=={x:141 for x in range(100,105)}
    assert len(set(i['item_key'] for i in panel['items']))==705
    def table(file,key):
        with (batch/file).open(newline='',encoding='utf-8-sig') as stream:
            rows=list(csv.DictReader(stream))
        result={(r['problem'],int(r['budget']),r[key]):r for r in rows}
        assert len(result)==len(rows)
        return result
    summary=table('v5_dev_summary.csv','method')
    paired=table('v5_dev_vs_fh_hetkg.csv','comparator')
    assert len(summary)==243 and len(paired)==226
    assert all(int(r['n_seeds'])==5 for r in summary.values())
    full='FH-HetKG'
    mg,ed,sk,rz='Microgrid-BESS-24','ED-Staff-24','HD-Skewed-20','Het-RZDT2'
    def get(p,b,m=full,k='hv'):
        return float(summary[p,b,m][k+'_mean'])
    operational=(ed,mg)
    g1=Counter()
    inv=Counter()
    hom=0
    strict=0
    for (p,b,m),r in paired.items():
        assert int(r['n_paired'])==5
        h,c,u=[float(r[k+'_diff']) for k in ('hv','cvr','u_beta')]
        np.testing.assert_allclose([h,c,u],[get(p,b,full,k)-get(p,b,m,k) for k in ('hv','cvr','u_beta')],atol=1.1e-7)
        if p in operational:
            if m in ['SHetKG',full+'-FixedStage']:
                g1['fail' if u<=0 or c>=0 else 'review' if h<0 else 'ok']+=1
            elif b==800 and not m.startswith(full):
                g1['fail' if h<=0 or u<=0 or c>0 else 'ok']+=1
            if m==full+'-Hom' and h>0 and u>0:
                hom+=1
        if m in [full+'-'+x for x in ['Hom','Gauss','Unrep','NoBasis','FixedStage']]:
            inv['total']+=1
            if h<0 and u<0:inv[m]+=1
        if p in (*operational,sk) and m==full+'-Gauss':
            strict+=int(h>0 and c<0)
    assert g1=={'fail':12,'ok':10} and strict==6 and hom==6
    assert inv['total']==73 and sum(inv.values())==82
    g2=[get(rz,b)>max(.92,get(rz,b,'SHetKG'),get(rz,b,'SAASBO-cMOO'),get(rz,b,full+'-Hom')) for b in (300,500,800)]
    assert g2==[False,True,True]
    n='Homo-Null-20'
    assert [abs(get(n,b)-get(n,b,full+'-Hom'))<.01 and get(n,b,full,'cvr')<=.01 for b in (300,500)]==[True,False]
    tm=lambda method:np.mean([get(p,800,method,'wall_time_sec') for p in (ed,mg,rz)])
    assert tm(full)<100 and tm('SHetKG')/tm(full)>=4
    print('Source',digest,'G1',dict(g1),'G2',g2,'G3',dict(inv),'strict',strict,'ops vs Hom',hom)
    print('B800 mean times Full, Stop, Cut',*[round(tm(full+suffix),5) for suffix in ('','-Stop','-Cut')])
    print('Certified G5 status',cert['gates']['G5'])
    # Conditional sensitivities use the rounded dossier outcomes, not independently merged shards.
    print('Microgrid CVR lower bound on fixing fallback rows alone',(5*get(mg,800,full,'cvr')-2)/5)
    print('Spectral RMSE lower bound fixing seed 102 alone',get('HD-Spectral-30',500,full,'logvar3_rmse')-2.166/5)
    print('RZ seed 102 HV required for rival, .95, .99',.576+5*(np.array([get(rz,300,'SAASBO-cMOO'),.95,.99])-get(rz,300)))
    print('ED HV required for 103 alone',5*(get(ed,300,'SHetKG')-get(ed,300)),.4+5*(get(ed,800,'BoTorch-qLogNEHVI')-get(ed,800)))

def belief(f,p,v=1.,j=1.):
    f=np.array([f],float)
    return (f,np.zeros_like(f),np.ones_like(f),np.array([p]),ndtri([p]),
            np.full((1,1,1),v),np.full((1,1,1),j),np.ones((1,1)),np.zeros(1),np.empty((1,0)))

def probes():
    obs=belief([.7,.6],.65)
    new=belief([.99,.99],.15)
    old=a.whole_block_plan(8,obs,new,[])
    g=a.repeat_curves(obs,[],8)[0][0]
    assert old.kind=='open' and old.block==1 and g[-1]>old.value
    print('Empty frontier: actual open',old.value,'suppressed repeat at 1,8',g[[0,7]])
    k=np.array([[0.]*7+[1.,1.]])
    e=np.array([[0.]+[1.e-6]*8])
    plan=a.block_decision(k,e)
    assert plan.kind=='open' and plan.block==1 and abs(plan.value-1e-6)<1e-12
    print('Fixed priority',plan)
    q=np.array([-.9159747417379732])
    rho=.5*np.sqrt(np.arange(1,4)/3)[None,:]
    tree=a._tree_rates(q,rho,np.ones((1,3)),np.zeros(1),.25)[0]
    actual=a.option_value(1.,q,.5)[0]
    assert tree==0 and actual>2e-4
    print('Rare admission: tree rate vs positive fixed duration rate',tree,actual/3)
    # Outside current reference, one noisy coordinate can still enter the physical box.
    outside=belief([1.02,.8],.9)
    det=a._areas(outside,np.empty((0,2)),np.array([1]))[0].item()
    outside[1][0,0]=.04
    noisy=a._areas(outside,np.empty((0,2)),np.array([1]))[0].item()
    assert det==0 and noisy>0
    print('Out of box, deterministic vs uncertain physical area',det,noisy)
    # Original P0s.
    for v,j in [(1.,0.),(0.,1.)]:
        assert np.all(a.repeat_curves(belief([.2,.3],.75,v,j),[0],8)[0]==0)
    za=ndtri(.05)
    k0=2*np.log(1.7)
    fun=lambda k:s.attenuated_tilt(za,.5625,za,[0.,k])[0]
    u,_,du=s.attenuated_tilt(za,.5625,za,[0.,k0])
    assert abs(du-(fun(k0+1e-5)-fun(k0-1e-5))/2e-5)<1e-9
    print('Attenuated event probability and log-slope derivative',ndtr(u),du)

def solve_dp(G):
    # G has columns 0,...,h, and zero-cost null options.
    j,h=len(G),G.shape[1]-1
    t=np.zeros((j+1,h+1))
    for i,row in enumerate(G):
        for c in range(h+1):
            t[i+1,c]=np.max(row[:c+1]+t[i,c::-1])
    return t

def exclusion_tables(G):
    h=G.shape[1]-1
    left=solve_dp(G)
    right=solve_dp(G[::-1])[::-1]
    tables=np.array([[max(left[i,:c+1]+right[i+1,c::-1]) for c in range(h+1)] for i in range(len(G))])
    return left[-1,h],tables

def lp_bound(curves):
    n,b=curves.shape
    # Dual: minimize lambda*h + sum_j v_j subject to v_j >= G_jk-lambda*k.
    A=np.column_stack((-np.tile(np.arange(b),n),-np.repeat(np.eye(n),b,axis=0)))
    ans=linprog(np.r_[b-1,np.ones(n)],A_ub=A,b_ub=-curves.ravel(),bounds=(0,None),method='highs')
    assert ans.success
    return ans.fun

def recourse(g,w):
    """g[j,z,b-1] is TOTAL conditional gain if job j uses b calls.
    First observation follows w. Other jobs stay fixed. No averaging over model identities."""
    n,nodes,h=g.shape
    G=np.column_stack((np.zeros(n),np.einsum('jzb,z->jb',g,w)))
    F,ex=exclusion_tables(G)
    # Exclusion capacities h-1, h-2, ..., 0
    reward=g+ex[:,None,h-1::-1]
    Q=reward.max(axis=2)@w
    choice=reward.argmax(axis=2)+1
    deletion=F-ex[:,h]
    j=np.lexsort((np.arange(n),-deletion,-Q))[0]
    return G,F,ex,Q,choice,j

def test_recourse():
    # h=3. Job 0 has stochastic returns, the other job rewards 2 calls.
    w=np.array([.5,.5])
    g=np.array([[[0.,0.,1.],[0.,0.,0.]],[[0.,.4,.4],[0.,.4,.4]]])
    G,F,ex,Q,b,j=recourse(g,w)
    assert j==0 and np.array_equal(b[j],[3,1]) and abs(Q[j]-.7)<1e-12 and F==.5
    print('Frozen optimum, conditional optimum, durations',F,Q[j],b[j].tolist())
    assert abs(Q[j]-np.dot(w,[1.,.4]))<1e-14
    # J=4 independent jobs. Exhaust all outside assignments and compare each branch of recourse.
    for h in range(1,6):
        z=np.arange(4*3*h).reshape(4,3,h)
        g=np.cumsum((np.cos(z*1.71)+1)/20,axis=2)
        w=np.array([.2,.3,.5])
        G,F,ex,Q,b,j=recourse(g,w)
        assert Q[j]>=F-1e-11
        for i in range(4):
            rivals=np.delete(G,i,0)
            values=[]
            for k in range(3):
                exact=max(g[i,k,st-1]+sum(rivals[t,c] for t,c in enumerate(cs))
                          for st in range(1,h+1) for cs in itertools.product(range(h+1),repeat=3)
                          if st+sum(cs)<=h)
                rem=h-b[i,k]
                assert abs(exact-g[i,k,b[i,k]-1]-ex[i,rem])<1e-12
                dyn=np.vstack((g[i,k]-g[i,k,0],rivals[:,:h]))
                ub=g[i,k,0]+lp_bound(dyn)
                assert -1e-10<=ub-exact<=np.ptp(dyn,axis=1).max()+1.e-10
                values.append(exact)
            assert abs(w@values-Q[i])<1.e-12
            assert Q[i]<=ex[i,h-1]+G[i,h]+1e-12
    print('Recourse, residual capacities, omission bounds and branchwise LP bounds verified')
    # Fixed frozen LP may be strictly below the value with recourse.
    assert abs(lp_bound(np.array([[0.,0.,0.,.5],[0.,0.,.4,.4]]))-17/30.0)<1e-12


def projected_checks():
    # Tower consistency of the conditional scalar experiment. The endpoint b=1 is explicit.
    pi=.65
    q=ndtri(pi)
    r1=.40
    for rb in (r1,.64,.89):
        cond=np.sqrt((rb*rb-r1*r1)/(1-r1*r1))
        def term(z):
            qp=(q+r1*z)/np.sqrt(1-r1*r1)
            return float(a.option_value(1.,qp,cond))*np.exp(-z*z/2)/np.sqrt(2*np.pi)
        pivot=(ndtri(.75)*np.sqrt(1-r1*r1)-q)/r1
        integrated=quad(term,-10,10,points=[pivot],epsabs=1e-10)[0]
        assert abs(integrated-a.option_value(1.,q,rb))<1e-8
    # Construct a two-mass law reproducing the reported Cut mean and variance, not its raw nodes.
    target=.90825937
    mean=.82480980
    var=.08992429
    lo=.2
    hi=mean+var/(mean-lo)
    pts=np.array([lo,hi])
    weight=np.array([(hi-mean)/(hi-lo),(mean-lo)/(hi-lo)])
    assert abs(weight@(pts-mean)**2-var)<1e-10 and var>target*(1-target)
    c=brentq(lambda c:weight@expit(logit(pts)+c)-target,-100,100)
    p=expit(logit(pts)+c)
    move=weight@(p-target)**2
    assert abs(weight@p-target)<1e-12 and move<=target*(1-target)
    print('Cut constructed-moment witness: corrected mean and projected variance',weight@p,move)
    # Local fractional Fisher site. Scratch objects are committed atomically.
    V=np.array([[1.,.2],[.2,.7]])
    J=np.array([[.8,-.4],[-.4,.7]])
    score=np.array([.35,-.1])
    grad=np.array([.1,.4])
    for power in [0.,.125,1.]:
        post=np.linalg.solve(np.eye(2)+V@(power*J),V)
        move=post@(power*score)
        rho=a.resolution(V[None],(power*J)[None],grad[None],[0.],[1])[0,0]
        np.testing.assert_allclose(rho**2,1-grad@post@grad/(grad@V@grad),atol=1e-14)
        if not power:
            assert np.array_equal(post,V) and np.array_equal(move,np.zeros(2))
        else:
            assert power*(score@move)-.5*move@np.linalg.inv(post)@move>0
    print('Static/conditional tower, zero-information and atomic update checks passed')

if __name__=="__main__":
    with threadpool_limits(limits=1):
        reports()
        probes()
        test_recourse()
        projected_checks()
    print('Checks complete. No optimization run in this mode.')

