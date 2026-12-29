"""Read-only reanalysis. Run with a pinned repository root as the only argument."""
import sys,csv,json,math,itertools
from collections import defaultdict
from fractions import Fraction as F
from statistics import mean
from pathlib import Path
path=Path(sys.argv[1])/"workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/hpc_summary"
def load(kind):
    with (path/("v7_2_mech_"+kind+".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
cert=json.loads((path/'MERGE_CERT_v7_2_mech.json').read_text())
assert cert['dev_seeds']==list(range(100,105)) and cert['complete'] and cert['valid']==510
assert cert['v72_source_sha256']=='e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645'
def key(r):return (r['problem'],int(r['budget']),r['method'])
data=defaultdict(dict)
new=[]
for r in load('runs'):
    s=int(r['seed'])
    assert s not in data[key(r)]
    n=int(r['n_rec'])
    r['cv']=F(int(r['n_oos_viol']),n) if n else F(1)
    assert abs(float(r['cv'])-float(r['cvr']))<1e-12
    data[key(r)][s]=r
    if r['method'].startswith("FH-"):new.append(r)
assert len(data)==102 and len(new)==330 and all(sorted(v)==cert['dev_seeds'] for v in data.values())
def eq(x,y):assert abs(float(x)-float(y))<1e-11,(x,y)
summary={key(r):r for r in load("summary")}
metrics=['hv','cvr','u_beta']
def val(r,k):return r['cv'] if k=='cvr' else float(r[k])
for k,g in data.items():
    t=summary[k]
    for m in metrics:
        v=mean(val(d,m) for d in g.values())
        eq(v,t[m+'_mean'])
        if m=='cvr':assert v==F(int(t['cvr_exact_num']),int(t['cvr_exact_den']))
print('Verified 102 five-seed groups and 510 rows including 330 new.')
print({k:sum(int(r[k]) for r in new) for k in new[0] if k.endswith('_count')})
print('max time',max(float(r['wall_time_sec']) for r in new))
assert all(key(r)[:2]==('ED-Staff-24',800) for r in new if int(r['fixed_fallback_count']))
q=[(float(v['scenario_root_agreement_mean']),k) for k,v in summary.items() if v['scenario_root_agreement_mean']]
print('root agreement means',min(q),max(q))
def signed(x):
    a=[z for z in x if z]
    r=[sum(2*(abs(t)<abs(z))+(abs(t)==abs(z)) for t in a)+1 for z in a] # doubled midranks
    observed=abs(sum(v if z>0 else -v for v,z in zip(r,a)))
    return mean(abs(sum(i*j for i,j in zip(r,signs)))>=observed for signs in itertools.product([1,-1],repeat=len(a)))
P='FH-HetKG-'
w={'report':[-1,-1,1,1],'rate':[-1,1,-1,1],'interaction':[1,-1,-1,1]}
computed={}
for kind in ['paired','factorial']:
    fam=defaultdict(list)
    for r in load(kind):
        p,b=r['problem'],int(r['budget'])
        if kind=='paired':
            g=r['method']
            coeff={g:1,r['comparator']:-1}
        else:
            g='effects'
            e=r['effect']
            coeff={P+m:F(c,1 if e=='interaction' else 2) for m,c in zip(['Control','PriceOnly','RewardOnly','R'],w[e])}
        fam[p,b,g].append(r)
        for k in metrics:
            agg=sum if k=='cvr' else math.fsum
            d=[agg(c*val(data[p,b,a][s],k) for a,c in coeff.items()) for s in cert['dev_seeds']]
            v=sum(d)/5
            eq(v,r[k+'_diff'])
            if k=='cvr':assert v==F(int(r['cvr_diff_num']),int(r['cvr_diff_den']))
            eq(signed([float(x) for x in d]),r[k+'_p'])
            assert sum((z<0 if k=='cvr' else z>0) for z in d)==int(r[k+'_wins'])
            if p!='Het-RZDT2':
                loo=[agg(d[:i]+d[i+1:])/4 for i in range(5)]
                for i,x in enumerate(loo):eq(x,r[k+'_without_'+str(100+i)])
                eq(min(loo),r[k+'_loo_min'])
                eq(max(loo),r[k+'_loo_max'])
        if kind=='paired' and b==800 and p!='Het-RZDT2' and g==P+'R' and r['comparator'] in [P+'R-Commit',P+'R-OneDraw']:
            x=[float(r[k]) for k in ['hv_diff','cvr_diff','u_beta_diff','u_beta_loo_min']]
            zero=int(summary[p,b,g]['n_admitted_zero_count'])
            computed[p+' '+g+' vs '+r['comparator']]=x[0]>0 and x[1]<=0 and x[2]>0 and x[3]>0 and zero==0
            print(p,r['comparator'],*x,'zero admitted',zero)
    for group in fam.values():
        for m in metrics:
            last=0.
            for i,r in enumerate(sorted(group,key=lambda a:float(a[m+'_p']))):
                last=max(last,min(1,(len(group)-i)*float(r[m+'_p'])))
                eq(last,r[m+'_holm'])
    print('Verified',kind,sum(map(len,fam.values())),'contrasts, including exact signed ranks, Holm and operational deletions.')
assert computed==cert['recourse'] and not any(computed.values())
for (p,b,m),a in sorted(summary.items()):
    if m!=P+'R': continue
    def z(variant): return float(summary[p,b,P+variant]['hv_mean'])
    print(p,b,'report with integer / rate',z('RewardOnly')-z('Control'),z('R')-z('PriceOnly'))
    if p=='Het-RZDT2':
        t=data[p,b,'SHetKG']
        u=data[p,b,P+'RewardOnly']
        win=[s for s in sorted(t) if t[s]['both_islands']=='True']
        d=[float(u[s]['hv'])-float(t[s]['hv']) for s in sorted(t)]
        print('parent both',win,'paired HV differences',d)
        print('conditional on parent both',*[mean(float(a[s]['hv']) for s in win) for a in [t,u]],'miss contribution',sum(v for s,v in zip(sorted(t),d) if s not in win)/5,'total',mean(d))
print('No simulator calls. Terminal zero admission counts taken from summary, receipt counts from certificate.')
