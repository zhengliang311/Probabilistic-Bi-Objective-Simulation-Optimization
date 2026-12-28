"""Round 17, offline audit of the committed compact evidence.
Use python -B -W error R17_Offline_Audit.py /path/to/repo
Expected checkout: 16effff32a47365f683106cb39fc30ee4dac0285.
Requires NumPy and SciPy. No simulator or optimizer calls, network or file writes.
Full action arrays and seed-level reports are not inputs to this calculation.
The eight held-out scramble vectors and both levels of 16 paired estimates are.
"""
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq
from scipy.stats import t

if not __debug__:
    raise RuntimeError("Run with assertions enabled.")
root=Path(sys.argv[1]).resolve()
src=Path("s_hetmoo_2026/s_hetmoo_cov")
out=root/src/"verification"
def read(key):
    return json.loads((out/(key+".json")).read_text())
def check(x,y,tol=1e-12):
    assert math.isclose(x,y,rel_tol=tol,abs_tol=tol),(x,y)
def lcb(x):
    return x.mean()-t.ppf(.95,len(x)-1)*x.std(ddof=1)/math.sqrt(len(x))
def fieller(x,y,stored):
    # Directly invert the paired Student statistic rather than reusing the code's formula.
    assert lcb(y)>0
    m=x.mean()/y.mean()
    lo=0. if np.all(x==0.) else brentq(lambda h:lcb(x-h*y),m-10.,m+1,xtol=1e-14)
    check(m,stored['estimate'])
    check(lo,stored['fieller_lcb95'])
    return m,lo

files=["__init__.py","coverage_dp.py","_coverage_dp_c.py","structural_theorems.py",
       "offline_studies.py","test_s_hetmoo_cov.py","lean/StructuralOR.lean"]
hasher=hashlib.sha256()
for file in files:
    rel=src/file
    hasher.update((rel.as_posix()+"\n").encode())
    hasher.update((root/rel).read_bytes())
assert hasher.hexdigest()=="34e68a790a004d00b410a378e4b764267b4d003ec24b18b2f53b10d61eaa3ae2"
print("Source manifest passed",hasher.hexdigest())

pair=read('attribution_mg')
assert (pair['seed'],pair['spent'],pair['seed_tag'],pair['scrambles'])==(100,227,99,16)
for rec in pair['levels']:
    raw={k:np.array(v) for k,v in rec['raw'].items()}
    assert len(raw)==10 and all(z.shape==(16,) for z in raw.values())
    gap=raw['leg_226']-raw['leg_1755']
    check(gap.mean(),rec['legacy_gap'])
    check(lcb(gap),rec['legacy_gap_lcb95'])
    print("\nMG paired estimates",rec['samples_per_scramble'],"legacy",gap.mean())
    for k in ('locked','neu','w'):
        row=rec['comparisons'][k]
        new=raw[k+'_226']-raw[k+'_1755']
        check(new.mean(),row['gap'])
        check(-lcb(-new),row['gap_ucb95'])
        check(lcb(.5*gap-new),row['signed_half_lcb95'])
        m,lo=fieller(gap-new,gap,row['fraction_removed'])
        assert lo>.5 and lcb(-new)>0 and lcb(gap)>0
        print(k,"gap",new.mean(),"fraction removed, LCB",m,lo)
    for k in ('pair_226','cluster_226'):
        m,lo=fieller(raw[k],gap,rec['forbidding'][k]['share_of_gap'])
        fieller(raw[k],raw['leg_226'],rec['forbidding'][k]['share_of_gain'])
        new=gap-raw[k]
        print(k,"legacy after forbidding, one-sided UCB",new.mean(),-lcb(-new))
        assert -lcb(-new)<0
    print("Maximum pair vs cluster discrepancy",abs(raw['pair_226']-raw['cluster_226']).max())
print("Named comparison fractional loss",gap.mean()/raw['leg_226'].mean())

ranks=read('full_menu_MG_frac1_ranks')
for name in ('sharp_w','neutral_l2'):
    result=read('full_menu_MG_frac1_'+name)
    assert len(result['fractions'])==1 and result['fractions'][0]['actions']==5337
    levels=result['fractions'][0]['levels']
    for key in ('chosen','single_site'):
        vec=[]
        for level,summary in zip(levels,result['regret'][key]['levels']):
            h={k:np.array(v) for k,v in level['heldout'].items()}
            assert all(v.shape==(8,) for v in h.values())
            assert level['heldout_challenger']['action']==level['chosen']['action']==5266
            assert level['heldout_single_site']['action']==5265
            y=h['challenger']
            x=y-h[key]
            assert np.allclose(x,h['loss_'+key],rtol=0,atol=1e-15)
            vec.append(x-.1*y)
            assert np.allclose(vec[-1],h['contrast_'+key],rtol=0,atol=1e-15)
            if key=='chosen': assert np.count_nonzero(x)==0
            m,lo=fieller(x,y,summary['heldout_relative_loss'])
        d=vec[1]-vec[0]
        check(d.mean(),result['regret'][key]['doubling_shift'])
        assert bool(lcb(d)<=1e-12 and lcb(-d)<=1e-12)==result['regret'][key]['stable']
        print(name,key,'held-out loss and lower bound',m,lo)
    tracked=ranks[name]['tracked']
    top=ranks[name]['top20']
    assert len(top)==20 and all(x['rank']==j+1 for j,x in enumerate(top))
    assert all(a['coupled_gain']>=b['coupled_gain'] for a,b in zip(top,top[1:]))
    assert top[0]['action']==5266 and top[13]['action']==5265
    assert tracked['226'][0]['action']==678 and tracked['226'][0]['rank']==97
    for site,j in [('226',0),('1755',1)]:
        key='w' if name=='sharp_w' else 'neu'
        check(raw[key+'_'+site].mean(),tracked[site][j]['coupled_gain'])
    print("Top-two reported gap",top[0]['coupled_gain']-top[1]['coupled_gain'])

# Production, development, mechanism comparisons. The committed p-values are
# inputs here. Raw ranks cannot be reconstructed from marginal means.
methods={"SHetKG","BoTorch-qLogNEHVI","SAASBO-cMOO","SK-MOO-MOCBA","MORBO-c","hetGP-cParEGO"}
excl='u_excl_mean'
cov='u_cov_mean'
def count(rows):
    return (sum(a['n_runs'] for a in rows),
            sum(round(a['n_runs']*a['b_ge2_positive_rate']) for a in rows),
            len(rows), sum(a[excl]>0>a[cov] for a in rows))
print("\nReports, shared failure count above 1e-12, cell means, positive-to-negative means")
totals=np.zeros(4,dtype=int)
for name in ('shetkg_prod','fh_dev','v72_mech'):
    d=read(name)
    cells=d['cells']
    with (out/(name+'.csv')).open(newline='',encoding='utf8') as f:
        csvrows=list(csv.DictReader(f))
    assert len(csvrows)==len(cells)
    for a,b in zip(cells,csvrows):
        for k,v in a.items():
            if v is None:assert not b[k]
            elif isinstance(v,str):assert v==b[k]
            else:check(v,float(b[k]))
        check(a[excl]-a[cov],a['redundancy_bonus_mean'])
    print(name,count(cells))
    totals+=np.array(count(cells))
    assert sum(r['n_runs'] for r in cells)==d['n_runs']
    if name=='shetkg_prod':
        primary=[a for a in cells if a['method'] in methods]
        assert count(primary)==(720,289,36,8)
        print("Planned production methods",count(primary))
        for problem in ('ED','Microgrid'):
            print(problem,count([a for a in primary if a['problem'].startswith(problem)]))
        # Fixed-report price sensitivity. hv_mean is physical feasible HV in these rows.
        intervals=[]
        for a in primary:
            scale=1.55*1.50 if a['problem'].startswith("ED") else 1.30*1.15
            h=a['hv_mean']/scale
            b=(h-a[excl])/3
            allbad=(h-a[cov])/3
            check(allbad-b,a['redundancy_bonus_mean']/3)
            assert h>0 and b>=-1e-14
            if a['method']=='BoTorch-qLogNEHVI' and a['problem'].startswith('ED'):
                intervals.append((b/(h+b),allbad/(h+allbad)))
        print("Post hoc ED sign intervals for fixed BoTorch reports",intervals)
        print("Their intersection",max(t[0] for t in intervals),min(t[1] for t in intervals))
        assert sum(v['count'] for v in d['missing_reports'])==5120
    idx={(r['problem'],r['budget'],r['method']):r for r in cells}
    groups=defaultdict(list)
    flips=[]
    for c in d['contrasts']:
        k=c['problem'],c['budget']
        groups[k].append(c)
        for metric in ['u_excl','u_cov']:
            check(idx[k+('SHetKG',)][metric+'_mean']-idx[k+(c['comparator'],)][metric+'_mean'],c[metric+'_diff'])
        assert c['sign_flip']==(c['u_excl_diff']*c['u_cov_diff']<0)
        if c['sign_flip']:flips.append(c)
        assert (c['u_excl_holm']<=.05)==(c['u_cov_holm']<=.05)
        assert not c['significance_flip']
    for g in groups.values():
        assert len(g)==5
        for metric in ['u_excl','u_cov']:
            adjusted=0.
            for i,c in enumerate(sorted(g,key=lambda c:c[metric+'_p'])):
                adjusted=min(1,max(adjusted,(5-i)*c[metric+'_p']))
                check(adjusted,c[metric+'_holm'])
    assert all(c['u_cov_holm']>.05 for c in flips)
    print("Contrasts, mean flips, rejections under each utility",len(d['contrasts']),len(flips),
          sum(c['u_cov_holm']<=.05 for c in d['contrasts']))
    if name=='shetkg_prod':
        assert len(flips)==4 and all(c['problem'].startswith('Microgrid') for c in flips)
print("All datasets combined descriptively",totals)
assert tuple(totals)==(2899,875,364,35)


term=read('terminal_selectors')
rows=term['snapshots']
assert len(rows)==15
print("\nSelector, number dominated, number strictly safer than every eligible dominator")
for k in ('mean_pareto','l2','w'):
    print(k,*(sum(r['selectors'][k][f] for r in rows) for f in ('dominated_eligible','dominated_safer')))
for r in rows:
    s=r['selectors']
    a,b,c=[s[k] for k in ('mean_pareto','l2','w')]
    assert c['w']>=max(a['w'],b['w'])-1e-12
    assert b['l2']>=max(a['l2'],c['l2'])-1e-12
    if r['problem'].startswith('Microgrid') and r['fraction'] in (.25,.75,.95):
        print("MG",r['fraction'],"sizes",a['size'],b['size'],c['size'],
              "values",a['w'],b['w'],c['w'],"ratio to parent",c['w']/a['w'])
        if r['fraction']==.75:
            assert b['dominated_eligible']==0
            print("Upper bound on gain from allowing dominated sites absolute, share of total gap",
                  c['w']-b['w'],(c['w']-b['w'])/(c['w']-a['w']))
print("Scaling repetitions per geometry in archived file",read('structural_theorems')['theorem4']['repeats'])
print("Compact evidence checks passed.")


# Optional new lemma in the review. These fixtures use exact rational arithmetic
# on integer cells. They are distinct from the pinned authors' tests.
from fractions import Fraction as F
from itertools import combinations
def first_discount_fixture(k):
    # A strict (x,y) antichain in a square with reference (k+1,k+1).
    # Only cells with k covers discount the usual penalty, from 3 to 1.
    rect=[(i,k+1-i) for i in range(1,k+1)]
    p=F(9,10)
    c=F(3,4)
    def optimum(last):
        probs=[p]*(k-1)+[last]
        eligible=[i for i,v in enumerate(probs) if v>=c]
        total=F()
        for size in range(1,len(eligible)+1):
            for S in combinations(eligible,size):
                val=F()
                for x in range(1,k+1):
                    for y in range(1,k+1):
                        covers=[probs[i] for i in S if rect[i][0]<=x and rect[i][1]<=y]
                        if covers:
                            gamma=1 if len(covers)==k else 3
                            val+=max(covers)-gamma*(1-max(covers))
                total=max(total,val)
        return total
    # Common intersection has area one.
    assert optimum(c)-optimum(c-F(1,100))==(3-1)*(1-p)
for k in range(2,9):
    first_discount_fixture(k)
print("Optional first-discount lemma: exact rational fixtures k=2,...,8 passed.")

