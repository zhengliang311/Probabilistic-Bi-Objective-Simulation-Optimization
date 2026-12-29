"""Check published v6 comparisons, original witnesses and a two-probe extension.
Run python -B FH_HetKG_v7_Checks.py /path/to/repo at 5865618. No simulator calls.
The two companion scripts are optional. This main file can be used alone.
"""
import sys, os, hashlib, json, csv, itertools, math, subprocess
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError("Enable assertions")
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
sys.dont_write_bytecode=True
import numpy as np
from scipy.special import ndtri
base=Path(sys.argv[1]).resolve()
proj=base/'s_hetmoo_2026'
cfg=proj/'cluster/fh_hetkg_v6_dev_20261227'
m=json.loads((cfg/'SOURCE_MANIFEST_SHA256.json').read_bytes())
expected='7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
missing=[]
for key,v in m.items():
    if '/' not in key:continue
    if not (proj/key).is_file():missing.append(key)
    else:assert sha(proj/key)==v,key
assert set(missing)<=set(['engineering_cases/ed24_pilot_summary.json'])
src={p.relative_to(proj).as_posix():sha(p) for p in (proj/'s_hetmoo_v6').glob('*.py')}
assert len(src)==6 and hashlib.sha256(json.dumps(src,sort_keys=True,separators=(',',':')).encode()).hexdigest()==m['v6_source_sha256']==expected
panel=json.loads((cfg/'manifests/dev_panel_705.json').read_bytes())
assert len(set(i['item_key'] for i in panel['items']))==len(panel['items'])==705
assert Counter(i['seed'] for i in panel['items'])=={k:141 for k in range(100,105)}
batch=base/'workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/hpc_summary'
cert=json.loads((batch/'MERGE_CERT_v6_dev.json').read_bytes())
assert cert['valid']==1215 and cert['v6_source_sha256']==expected and cert['complete']
assert cert['dev_seeds']==list(range(100,105))
def read(s):
    with open(batch/s,encoding='utf8') as h:return list(csv.DictReader(h))
S=read('v6_dev_summary.csv')
C=read('v6_dev_vs_fh_hetkg.csv')
M={(r['problem'],int(r['budget']),r['method']):r for r in S}
F='FH-HetKG'
ops={'ED-Staff-24','Microgrid-BESS-24'}
def get(p,b,a,k):return float(M[p,b,a][k+'_mean'])
assert len(S)==len(M)==243 and len(C)==226 and all(int(r['n_seeds'])==5 for r in S)
for r in C:
    p,b,a=r['problem'],int(r['budget']),r['comparator']
    assert int(r['n_paired'])==5
    for k in ('hv','u_beta','cvr'):
        assert abs(get(p,b,F,k)-get(p,b,a,k)-float(r[k+'_diff']))<2e-8
cells=[(p,b) for p,b,a in M if a==F]
abl=[F+'-'+k for k in ('FixedStage','Unrep','Gauss','NoBasis','Hom')]
def gate(arm):
    lost=Counter()
    nabl=G1=G1n=gauss=hom=0
    RZ=[];null=[];spec=[];wall=[];miss=[]
    for p,b in sorted(cells):
        def delta(a):return [get(p,b,arm,k)-get(p,b,a,k) for k in ('hv','cvr','u_beta')]
        for a in abl:
            if (p,b,a) not in M:continue
            h,c,u=delta(a)
            nabl+=1
            if h<0 and u<0:lost[a]+=1
        if p in ops:
            for a in [j for i,t,j in M if i==p and t==b]:
                h,c,u=delta(a)
                if a in ('SHetKG',F+'-FixedStage'):ok=h>=0 and c<0 and u>0
                elif b==800 and not a.startswith(F):ok=h>0 and c<=0 and u>0
                else:continue
                G1n+=1;G1+=int(ok)
                if not ok:miss.append([p,b,a])
            h,c,u=delta(F+'-Hom');hom+=int(h>0 and u>0)
        if p in ops or p=='HD-Skewed-20':
            h,c,u=delta(F+'-Gauss');gauss+=int(h>0 and c<0)
        if p=='Het-RZDT2':RZ.append(get(p,b,arm,'hv')>max(.92,*[get(p,b,a,'hv') for a in ('SHetKG','SAASBO-cMOO',F+'-Hom')]))
        if p=='Homo-Null-20':null.append(abs(delta(F+'-Hom')[0])<.01 and get(p,b,arm,'cvr')<=.01)
        if p=='HD-Spectral-30':spec.append(get(p,b,arm,'logvar3_rmse')<=(.35 if b==300 else .33))
        if b==800:wall.append(get(p,b,arm,'wall_time_sec'))
    assert G1n==22 and nabl==73
    return dict(ops_pass=G1,ops_miss=miss,RZ=RZ,null=null,spectral=spec,gauss=gauss,hom=hom,inversions=sum(lost.values()),by_arm=lost,seconds=float(np.mean(wall)))
arms=[F,F+'-AlwaysTilt',F+'-Commit',F+'-OptAnchor']
scores={a:gate(a) for a in arms}
assert [scores[F][k] for k in ['ops_pass','RZ','gauss','hom','inversions']]==[9,[False]*3,4,1,36]
assert all(scores[F]['null']+scores[F]['spectral'])
assert scores[F]['by_arm']=={F+'-FixedStage':11,F+'-Hom':10,F+'-Gauss':9,F+'-Unrep':6}
oracle={}
for p,b in sorted(cells):
    if p in ops or p=='Het-RZDT2':
        oracle[p+' '+str(b)]=max((get(p,b,a,'hv'),a) for a in arms)
sys.path.insert(0,str(proj))
from s_hetmoo_v6 import allocation_v6 as al
def singleton():
    def site(f,p,j):
        Y=np.array([f])
        return Y,np.zeros_like(Y),np.ones_like(Y),np.array([p]),np.array([ndtri(p)]),np.ones((1,1,1)),np.array([[[j]]]),np.ones((1,1)),np.zeros(1),np.empty((1,0))
    old=site([.8,.8],.75,480.)
    new=site([.2,.2],.6,1.62e-5)
    plan=al.whole_block_plan(8,old,new,[0])
    branch=al.resolve_probe_continuation(plan,np.array([0.,0.,-2.5]))
    rival=math.log(.8**2-.2**2)+float(al.log_option_value(ndtri(.6),np.sqrt(7*1.62e-5/(1+7*1.62e-5))))
    assert branch.block==8 and rival>branch.log_value
    return dict(chosen=branch.block,chosen_log=branch.log_value,rival_log=rival)
def enumerate_pairs():
    """Frozen conditionally additive finite tables. Buy one or two probes, then solve residual MCKP."""
    rng=np.random.default_rng(100);n=4
    runs=0;max_err=0.;max_gain=0.
    for h in range(2,7):
        for _ in range(10):
            mass=np.array([.23,.77])
            table=np.zeros((n,2,h+1))
            table[:,:,1:]=np.cumsum(rng.uniform(-.1,1,size=(n,2,h)),axis=2)
            G=mass@table
            static=al.portfolio(G,h)[0]
            v1=static;v2=static
            grid=np.array([r for r in itertools.product(range(h+1),repeat=n) if sum(r)<=h])
            for k in (1,2):
                for chosen in itertools.combinations(range(n),k):
                    est=0.
                    for node in itertools.product(range(2),repeat=k):
                        cap=h-k
                        rows=G[:,:cap+1].copy()
                        baseval=0.
                        truth=G.copy()
                        for i,z in zip(chosen,node):
                            truth[i]=table[i,z]
                            baseval+=truth[i,1]
                            rows[i]=truth[i,1:cap+2]-truth[i,1]
                        val=baseval+(al.portfolio(rows,cap)[0] if cap else 0)
                        lp=baseval+al.lp_dual_bound(rows,cap)
                        feasible=grid[(grid[:,chosen]>=1).all(1)]
                        brute=truth[np.arange(n),feasible].sum(1).max()
                        max_err=max(max_err,abs(val-brute))
                        assert -1e-11<=lp-val<=np.ptp(rows,axis=1).max()+1e-11
                        est+=val*mass[list(node)].prod()
                        runs+=1
                    if k==1:v1=max(v1,est)
                    v2=max(v2,est)
            assert v2>=v1>=static
            max_gain=max(max_gain,v2-v1)
    assert max_err<1e-11 and max_gain>1e-4
    return dict(branches=runs,max_abs_error=max_err,max_second_probe_gain=max_gain)
def stopping():
    """Test the recombining stopping recursion against the full ordered tree."""
    # Conditional on a latent type, observations are independent categorical draws.
    P=np.array([[.54,.35,.11],[.10,.30,.60]])
    w=np.array([.61,.39]);h=8
    out=np.array([[0.,.02,.05,.09,.14,.15,.16,.18,.2],[0.,.05,.057,.075,.1,.11,.2,.22,.23]])
    f=[al.portfolio(out[:,:k+1],k)[0] if k else 0. for k in range(h+1)]
    u=[al.lp_dual_bound(out[:,:k+1],k) for k in range(h+1)]
    def local(n):
        weights=w*np.prod(P**n,axis=1)
        weights/=weights.sum()
        return max(0.,(weights[0]-.75)/.25),weights@P
    v={};vbar={};forced={}
    for t in range(h,-1,-1):
        for i in range(t+1):
            for j in range(t+1-i):
                n=(i,j,t-i-j)
                L,mass=local(n)
                stop=L+f[h-t]
                upper=L+u[h-t]
                forced[n]={t:stop}
                if t<h:
                    kids=[tuple(np.array(n)+e) for e in np.eye(3,dtype=int)]
                    future=lambda q:sum(z*q[k] for z,k in zip(mass,kids))
                    stop=max(stop,future(v));upper=max(upper,future(vbar))
                    for b in range(t+1,h+1):
                        forced[n][b]=sum(z*forced[k][b] for z,k in zip(mass,kids))
                v[n]=stop;vbar[n]=upper
    def tree(path):
        n=np.bincount(path,minlength=3)
        L,mass=local(n)
        val=L+f[h-len(path)]
        if len(path)<h:val=max(val,sum(z*tree(path+[i]) for i,z in enumerate(mass)))
        return val
    exact=tree([]);key=(0,0,0)
    single=max(f[h],sum(z*max(forced[tuple(k)].values()) for z,k in zip(w@P,np.eye(3,dtype=int))))
    static=max(forced[key].values())
    assert abs(v[key]-exact)<1.e-12
    assert vbar[key]+1.e-12>=exact>=single-1.e-12 and single>=static-1.e-12
    assert vbar[key]-exact<=max(np.array(u)-f)+1.e-12
    return dict(states=len(v),tree_nodes=(3**(h+1)-1)//2,static=static,one_probe=single,
                optimal_stopping=exact,lp_upper=vbar[key],tree_difference=abs(v[key]-exact))
out=dict(source=expected,verified=sum('/' in k for k in m)-len(missing),missing=missing,checked_paired_contrasts=len(C),
    static_comparisons_against_v6_controls=scores,oracle_hv=oracle,singleton=singleton(),paired_probe=enumerate_pairs(),stopping=stopping())
for file in ('v7_proj.py','FH_HetKG_v7_Site_Checks.py'):
    p=Path(__file__).with_name(file)
    if p.is_file():out[p.stem]=json.loads(subprocess.check_output([sys.executable,'-B',str(p),str(base)]))
print(json.dumps(out,indent=2,allow_nan=False))
