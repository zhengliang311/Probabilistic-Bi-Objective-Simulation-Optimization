"""Offline recomputation of Batch 024. Run from the c41900a root with Python 3.11+.
Usage: python -W error /path/SCAP_R3_2_Audit.py [new.csv]
No solver, terminal labels or simulator calls. Does not certify Slurm receipts.
"""
import json,hashlib,sys,csv
from pathlib import Path
from statistics import mean
from collections import Counter
from math import isclose,isfinite
root=Path('workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics')
base=Path('s_hetmoo_2026')
files='__init__.py acquisition_report.py mean_proposals.py runner.py variance_event.py'.split()
paths=[base/'s_hetmoo_scap'/name for name in files]
def require(x,reason):
    if not x:raise ValueError(reason)
def digest(file): return hashlib.sha256(file.read_bytes()).hexdigest()
def lf(x):return x.read_bytes().replace(b'\r\n',b'\n')
raw=''.join(f'{p.relative_to(base).as_posix()}:{hashlib.sha256(lf(p)).hexdigest()}\n' for p in paths)
require(hashlib.sha256(raw.encode()).hexdigest()=='c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2','base digest after LF normalization')
require(sum(len(lf(p).splitlines()) for p in paths)==1099,'LOC')
D={}
seeds=list(range(100,105))
panels=('exp_b_results','exp_c_results','f2_o2_factorial_results','combined_adaptive_nosplit')
stems=['exp_b_ownership_ablation']+['exp_c_pruned_r32_screen']*3
hashes={'exp_b_results': '4c6e9ea643244355c5b022e849322b03e465885d1063162862522b5e63d2199f', 'f2_o2_factorial_results': '1a69efef6e330991d712de5d40fa995fee2c8176d541c6646253a828f2a7b3cd', 'exp_c_results': 'd9ac9040527558e4859f71bca58eb3d1e480f20596e3dee0ef3ec10349350525', 'combined_adaptive_nosplit': 'c7c6224937ff0e522bfb9849831c3fdc73a7a84e6fd6b7c2badfa501225ec07e'}
for folder,name,n in zip(stems,panels,(355,150,110,10)):
    file=root/folder/(name+'.json')
    require(hashlib.sha256(lf(file)).hexdigest()==hashes[name],name+' LF digest')
    data=json.loads(file.read_bytes())
    if name==panels[0]:B=data
    require(len(data['runs'])==n,name)
    for x in data['runs']:
        k=tuple(x[v] for v in ('arm','cell','mode','seed'))
        arm,c,m,s=k
        require(s in seeds and c in range(6) and m in ('Full','NoCross','NoSplit') and k not in D,k)
        require(all(isfinite(x[field]) for field in ('u_cov','hv_disp','hv_raw','cvr','min_gap','mix_error')),k)
        require(x['min_gap']>=-1e-10 and x['mix_error']<1e-9 and 0<=x['cvr']<=1,k)
        require(m!='NoCross' or x['cross']==0,k)
        require(m!='NoSplit' or (x['splits']==[0]*3 and x['slope_counts']==[4]*3),k)
        if x.get('blocks'):
            require(sum(int(t[-1])*v for t,v in x['blocks'].items())==x['budget'],k)
        if x['arch'] is not None:
            require(x['arch']>=x['hv_disp']-1e-10,k)
            require(abs(x['discovered']-x['omission']-x['charge']-x['u_cov'])<1e-10,k)
        D[k]=x
print('Record counts',Counter(k[2] for k in D))
print('NoCross discretionary pair checks',sum(x.get('pair_checks',x['pairs']-x['blocks'].get('mandatory2',0) if 'blocks' in x else 0) for k,x in D.items() if k[2]=='NoCross'))
print('B plans',sum(x['plans'] for x in B['runs']),'minimum gap',min(x['min_gap'] for x in B['runs']))
probes=[t['variants'] for x in B['runs'] for t in x.get('matched',[])]
for a,b in [('O1_exact','O2_exact'),('O1_paid_only','O2_all_slate')]:
    print('same action',a,b,sum(r[a]['original']['action']==r[b]['original']['action'] for r in probes),len(probes))
labels=('Microgrid','RZDT2','Nonlin','Spectral','Null','ED')
def get(a,j,key='u_cov',mode='Full'):
    return [D[a,j,mode,s][key] for s in seeds]
def contrast(a,b,j,key='u_cov'):
    return [x-y for x,y in zip(get(a,j,key),get(b,j,key))]
def loso(d):
    return min(mean(d[:i]+d[i+1:]) for i in range(len(d)))
def gate(a,j):
    u,h,c=map(lambda k:mean(get(a,j,k)),['u_cov','hv_disp','cvr'])
    service=sum(get(a,j,'pos_hv'))
    if j==0:return u>0 and c<=.25 and service>=4
    if j==1:return h>=.96 and sum(get(a,j,'dual'))>=4
    if j in (2,3):return mean(get(a,j,'arch'))>=(.98 if j==2 else .955) and c<=.10
    if j==4:return c<=.10
    return u>=.15 and service==5
def gap(a,mode,cells):
    return [mean(D[a,j,'Full',s]['u_cov']-D[a,j,mode,s]['u_cov'] for j in cells) for s in seeds]
P,V,U,N,T,Q='CombinedAdaptive','F2_O2_exact','F2_O2','P2_O1_exact','P3_O2','P4_O2_exact'
for a in [N,T,Q,P,V,U]:
    yes=''.join('+' if gate(a,j) else '-' for j in range(6) if (a,j,'Full',100) in D)
    series=get(a,2,'arch')
    print(a,'available outcomes in index order',yes,'Nonlin',mean(series),'LOSO103',mean(series[:3]+series[4:]))
    if (a,3,'NoCross',100) in D:
        d=gap(a,'NoCross',(0,2,3))
        print('  DX',mean(d),loso(d))
print('Three-way path from P to V to U')
for j in [0,1,2,3,4,5]:
    for k in ('u_cov','arch','hv_disp','cvr','unique','repeat_calls','pairs'):
        if k=='arch' and j in (0,5):continue
        x,y,z=[mean(get(a,j,k)) for a in [P,V,U]]
        print(labels[j],k,*[round(v,8) for v in (x,y,z,y-x,z-y)])
    print('interaction F2 × exact scale, all-slate, utility',mean(contrast(V,Q,j))-mean(contrast(U,T,j)))
f=[]
for a,b in [(P,N),(U,T),(V,Q)]:
    d=contrast(a,b,2,'arch')
    print(a,b,'F2 archive change',d,mean(d),'change distinct',mean(contrast(a,b,2,'unique')))
    f.append(d)
h=list(map(mean,zip(*f)))
print('F2 mean across three',mean(h),'fraction 103',h[3]/sum(h),'excluding 103',mean(h[:3]+h[4:]))
print('F2 vs original exchange given F1,A,O2, Nonlin 103',[(a,D[a,2,'Full',103]['arch'],D[a,2,'Full',103]['unique']) for a in [T,U]])
out=[]
for a in [P,V,U,Q]:
    d=gap(a,'NoSplit',(2,3))
    print(a,'DP',mean(d),'min delete one ID',loso(d),'by ID',d)
    for j in (2,3):
        for s in seeds:
            x,y=(D[a,j,m,s] for m in ('Full','NoSplit'))
            if sum(x['splits'])==0:
                require(all(x[k]==y[k] for k in ('u_cov','unique','pairs','cvr','arch','kg_flips','repeat_calls','plans','size','charge','omission')),(a,j,s))
            delta=x['u_cov']-y['u_cov']
            parts=(x['discovered']-y['discovered'],y['omission']-x['omission'],y['charge']-x['charge'])
            require(abs(sum(parts)-delta)<1e-10,(a,j,s))
            out.append(dict(arm=a,cell=labels[j],seed=s,splits=str(x['splits']),full_u=x['u_cov'],unsplit_u=y['u_cov'],
                       delta_u=delta,discovery_gain=parts[0],omission_saved=parts[1],charge_saved=parts[2],
                       full_cvr=x['cvr'],unsplit_cvr=y['cvr'],full_arch=x['arch'],unsplit_arch=y['arch']))
print('NoSplit total',len(out),'zero crossings',sum(x['splits']=='[0, 0, 0]' for x in out))
if len(sys.argv)>1:
    with open(sys.argv[1],'x',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=out[0].keys())
        writer.writeheader()
        writer.writerows(out)
