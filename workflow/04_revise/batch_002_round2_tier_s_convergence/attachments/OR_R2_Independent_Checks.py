"""Read-only companion to the review of the 1,667-line manuscript.
Use Python 3.11+, NumPy and SciPy. Run without -O.
python3 OR_R2_Independent_Checks.py /path/to/checkout /path/to/expanded_source.txt
The second argument is optional. Use the checkout at 83ab46def81301214a965ff372ac8d255e7dd361.
The two local solver modules are imported directly. No simulations or network calls.
All empirical tests use the saved summaries and scramble vectors, not per-run outcomes.
"""
from pathlib import Path
from itertools import combinations, groupby
from collections import Counter
import argparse
import importlib.util
import json
import math
import re
import sys
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import t as student

sys.dont_write_bytecode = True


def import_solver(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = mod
    spec.loader.exec_module(mod)
    return mod


def enumerate_reports(xy, prob, beta):
    # Integer scales for (x,y) and p are 8 and 16. Scores use 64*16.
    n = len(prob)
    elig = sorted((i for i in range(n) if prob[i] >= 16-beta and max(xy[i]) < 8),
                  key=lambda i: xy[i][0])
    reports = []
    for k in range(len(elig)+1):
        for ids in combinations(elig, k):
            if any(not (xy[i][0] < xy[j][0] and xy[i][1] > xy[j][1])
                   for i,j in zip(ids,ids[1:])):
                continue
            # Unit cells in the integer lattice provide an independent area integral.
            w = l2 = 0
            for x in range(min([xy[i][0] for i in ids]+[8]),8):
                for y in range(min([xy[i][1] for i in ids]+[8]),8):
                    cover = [i for i in ids if xy[i][0] <= x and xy[i][1] <= y]
                    if not cover:
                        continue
                    best = max(prob[i] for i in cover)
                    density = (best-16+beta)*16//beta
                    w += density
                    l2 += density if len(cover)==1 else max(prob[i] for i in cover[-2:])
            reports.append((frozenset(ids),w/1024,l2/1024))
    return reports


def probe_dp(root):
    cov = import_solver(root/'s_hetmoo_cov/coverage_dp.py')
    leg = import_solver(root/'s_hetmoo_v8/pareto_dp_v8.py')
    rng = np.random.default_rng(20261228)
    checked = Counter()
    for run in range(1200):
        n, beta = run % 10, (1,4,8,16)[(run//10)%4]
        xy = rng.integers(-2,10,size=(n,2)).tolist()
        if run%3 == 0:
            xy = [[i-1,7-i] for i in range(n)]
        p = rng.choice([0,max(0,15-beta),16-beta,16-beta,16-beta//2,16],size=n).tolist()
        reports = enumerate_reports(xy,p,beta)
        f = np.reshape(xy,(-1,2))/8
        args = f,np.array(p)/16,beta/16
        for col,sol in [(1,cov.solve_coverage_all_deletions(*args)),
                        (2,leg.solve_robust_pareto_all_deletions(*args))]:
            vals = {r[0]:r[col] for r in reports}
            opt = max(vals.values())
            assert opt == (sol.value if col==1 else sol.lower)
            assert vals[frozenset(sol.indices)] == opt
            assert len(sol.deletion_values)==n
            for i in range(n):
                assert max(v for s,v in vals.items() if i not in s) == sol.deletion_values[i]
                for j in range(i):
                    assert max(v for s,v in vals.items() if i not in s or j not in s) == max(
                        sol.deletion_values[i],sol.deletion_values[j])
        checked.update(archives=1, legal_reports=len(reports), deletions=n, pairs=n*(n-1)//2)
    print("Small integer-grid probe, counts per score",dict(checked))
    original = leg._hull
    calls = []
    def count_hull(*args):
        calls.append(1)
        return original(*args)
    leg._hull = count_hull
    x = np.arange(165)/256
    for rep in range(8):
        f = np.column_stack((x,x[::-1]))
        p = .75+rng.integers(0,2,len(x))/2048
        a,b = leg.solve_robust_pareto_all_deletions(f,p),leg.solve_robust_pareto_cubic(f,p)
        assert a.lower == b.lower and np.array_equal(a.deletion_values,b.deletion_values)
    assert calls
    print("Eight 165-site chains, number of hull calls",len(calls))
    # A mean-preserving update of one coordinate can lower optimal W.
    eps = 1/64
    def covered(x):
        return cov.solve_coverage_all_deletions([[.2,.2],[x,.5]],[.875,1.]).value
    gain = (covered(.2-3*eps)+covered(.2+eps))/2-covered(.2-eps)
    assert abs(gain+.06)<1e-13
    print("Moving-coordinate expected change",gain)


def check_normal():
    zc=ndtri(.75)
    for vanishing,r,percentage in [(False,.001,60.20),(False,1e-6,98.74),
                                    (True,.001,60.31),(True,.0001,87.40)]:
        a = r*r if vanishing else r
        def objective(z):
            pa,pb = [ndtr((zc-a+load*z)/math.sqrt(1-load**2)) for load in (a,r)]
            qa,qb=4*pa-3,4*pb-3
            pair=.08*(qa+qb)+.16*max(pa,pb) if min(qa,qb)>=0 else 0
            return max(0.,.24*qa,.24*qb,pair)
        def integrate(fun, points):
            return quad(lambda z: math.exp(-z*z/2)/math.sqrt(2*math.pi)*fun(z),-11,11,
                        points=sorted(set(points)),epsabs=1e-14,epsrel=1e-12)[0]
        gb=integrate(objective,[a/v-zc*v/(1+math.sqrt(1-v*v)) for v in (r,a)])
        gd=integrate(lambda z: .96*max(ndtr((ndtri(.75+.25*math.sqrt(r))+r*z)
                                            /math.sqrt(1-r*r))-.75,0),[0])
        loss=100*(1-gd/gb)
        assert abs(loss-percentage)<.005
        print("Fig. 2", "vanishing" if vanishing else "fixed", r, loss)


def fieller(x,y):
    # Solve the quadratic for the lower endpoint of a one-sided t inversion.
    a,b=x.mean(),y.mean()
    u,v,w=(np.cov(x,y)*student.ppf(.95,len(x)-1)**2/len(x))[[0,0,1],[0,1,1]]
    assert b>math.sqrt(w)
    return min(np.roots([b*b-w,-2*(a*b-v),a*a-u]))


def round2_pricing(d,raw,delta):
    # Solely the 16 stored scramble means. No witness-level outcomes are assumed.
    old,locked,w = [delta(key).mean() for key in ['leg','locked','w']]
    u0 = 1e6*(d['pre_state']['w'] - d['pre_state']['locked'])
    ua = u0+(raw['w_226']-raw['locked_226']).mean()
    ub = u0+2*(raw['w_1755']-raw['locked_1755']).mean()
    h = old-locked
    xmin,xmax = -(ub+u0)/2,ua
    sharp = (h-.75*xmax, h-.75*xmin)
    fixed = (locked+xmin, locked+xmax)
    out = lambda bounds: (math.floor(100*bounds[0])/100, math.ceil(100*bounds[1])/100)
    print('U0, UA, UB (micro-units)',u0,ua,ub)
    print('Locked share (%)',100*h/(old-w),'minimum sharp share of original gap (%)',100*sharp[0]/old)
    print('Reimbursement enclosure, then outward-rounded', sharp, out(sharp))
    print('Locked W enclosure, then outward-rounded',fixed,out(fixed))
    assert out(sharp)==(301.11,578.73) and out(fixed)==(-247.32,122.84)
    assert 79.60 < 100*sharp[0]/old < 79.61
    assert round(100*h/(old-w),2)==98.91 and locked<0<old
    assert fixed[0]<0<fixed[1]


def check_revision_math():
    from fractions import Fraction as F
    # Exact cell integration over staircase bands for a strict chain.
    # Heights are measured from the reference line. Row fields are x, height, p.
    def values(rows,gamma):
        v=l2=n=w=F(0)
        for j,(x,height,p) in enumerate(rows):
            width=(rows[j+1][0] if j+1<len(rows) else 1)-x
            for i in range(j+1):
                area=width*(rows[i][1]-(rows[i-1][1] if i else 0))
                cover=rows[i:j+1]
                m=max(r[2] for r in cover)
                t=max(r[2] for r in cover[-2:])
                v+=area*(m-gamma[len(cover)-1]*(1-m))
                l2+=area*((4*t-3) if i==j else t)
                w+=area*(4*m-3)
                n+=area*(4*t-3)
        return v,l2,n,w
    # A report S need not satisfy d(S) <= W* - N(S*_L2).
    sites=[(F(1,10),F(9,10),F(1)),(F(2,10),F(91,100),F(3,4)),(F(3,10),F(92,100),F(3,4))]
    records=[values(s,[3,0,0]) for j in range(4) for s in combinations(sites,j)]
    for v,l,n,w in records:
        assert v-l==(w-n)/4 and v-w==l-n-F(3,4)*(w-n)
    wstar=max(r[3] for r in records)
    lstar=max(r[1] for r in records)
    assert all(n==wstar for v,l,n,w in records if l==lstar)
    assert records[-1][3]-records[-1][2]==F(63,100)
    print('Generic d(S) vs locked-witness upper bound',float(records[-1][3]-records[-1][2]),0.)
    # Example 1, family comparison for EC A.3
    base=F(64,100)
    assert base+F(4,100)*(F(81,100)-base)==F(6468,10000)
    # Downward steps including a preceding strict increase. Check k up to 8.
    for k in range(2,9):
        eps=F(1,1000*k)
        high=1-eps**3
        pts=[(F(1,2)+i*eps,F(1,2)-(k-1-i)*eps,high if i<k-1 else F(3,4)) for i in range(k)]
        first=[3]*(k-1)+[2]
        schedules=[first,[3]+[6+i for i in range(k-2)]+[1],[3+i for i in range(k)]]
        for i,g in enumerate(schedules):
            left=max(values(s,g)[0] for j in range(k) for s in combinations(pts[:-1],j))
            at=max(values(s,g)[0] for j in range(k+1) for s in combinations(pts,j))
            if i==0:
                assert at-left==(1-high)*(F(1,2)-(k-1)*eps)**2
            assert (at>left)==(i<2)
    print('Exact rational eligibility checks passed for 21 schedule/geometry cases.')
    # Corollary 3, integrate the expected absolute change, for both loading signs.
    for p in (.01,.25,.5,.75,.99):
        for a in (-.8,-.3,-.001,.001,.3,.8):
            s=math.sqrt(1-a*a)
            z=ndtri(p)
            val=quad(lambda t: math.exp(-.5*t*t)/math.sqrt(2*math.pi)*abs(ndtr((z+a*t)/s)-p),
                     -11,11,points=[-z*a/(1+s)],epsabs=1e-13)[0]
            assert val<=math.sqrt(2)/math.pi*abs(a)/s+1e-12
    print('Corollary 3 Gaussian bound, 30 numerical checks passed.')
    assert 1.-2.**-54==1. and 1.-math.nextafter(2.**-54,1.)<1.
    assert 1.-1e-16==math.nextafter(1.,0.)
    print('Binary64: 1 - 1e-16 =',1.-1e-16,'q(1) from direct subtraction =',(1.-(1.-1e-16))/1e-16)


def verify_hull_use(root):
    # Reconstruct _scaling's input stream. Compare values, never interpret new timings.
    leg=import_solver(root/'s_hetmoo_v8/pareto_dp_v8.py')
    original=leg._hull
    calls=[]
    def count(*args):
        calls.append(1)
        return original(*args)
    leg._hull=count
    rng=np.random.default_rng(1705)
    for m in (25,50,100,200,400,600):
        x=np.arange(1,m+1)/(m+1)
        for f in (np.column_stack((x,1-x)),rng.random((m,2))):
            p=rng.uniform(.75,1.,m)
            a=leg.solve_robust_pareto_all_deletions(f,p)
            b=leg.solve_robust_pareto_cubic(f,p)
            assert a.lower==b.lower and np.array_equal(a.deletion_values,b.deletion_values)
    assert not calls
    print('Twelve scaling cases, zero hull invocations, all L2 deletion arrays match.')


def evidence(root,src):
    folder = root/'s_hetmoo_cov/verification'
    def read(name):
        return json.loads((folder/(name+'.json')).read_text(encoding='utf-8'))
    def margin(x):
        return student.ppf(.95,len(x)-1)*x.std(ddof=1)/math.sqrt(len(x))
    d=read('attribution_mg')
    raw={k:np.array(v)*1e6 for k,v in d['levels'][1]['raw'].items()}
    delta=lambda name: raw[name+'_226']-raw[name+'_1755']
    round2_pricing(d,raw,delta)
    old=delta('leg')
    results={}
    for name in ('leg','ban','locked','neu','w'):
        gap=old-raw['pair_226'] if name=='ban' else delta(name)
        pre=d['pre_state']['leg' if name=='ban' else name]*1e6
        ci=gap.mean()+(-1 if name=='leg' else 1)*margin(gap)
        frac=[] if name=='leg' else [100*(1-gap.mean()/old.mean()),100*fieller(old-gap,old)]
        b=raw[('leg' if name=='ban' else name)+'_1755'].mean()
        results[name]=[gap.mean()+b,b,gap.mean(),ci,*frac]
        print("Table 3",name,np.round(results[name],5),"pre-value",round(pre,5))
    post=(delta('locked')-old).mean()+.5e6*(d['pre_state']['locked']-d['pre_state']['leg'])
    print('Locked minus legacy, post and baseline terms',post,(delta('locked')-old).mean()-post)
    assert max(abs(raw['pair_226']-raw['cluster_226'])) < 1e-9
    ranks=read('full_menu_MG_frac1_ranks')
    assert [a['action'] for a in ranks['sharp_w']['top20']]==[a['action'] for a in ranks['neutral_l2']['top20']]
    for name,r in ranks.items():
        first,second=r['top20'][:2]
        assert first['action']==5266 and r['tracked']['226'][0]['rank']==97
        print(name,'runner-up gap',first['coupled_gain']-second['coupled_gain'])
        for lev in read('full_menu_MG_frac1_'+name)['fractions'][0]['levels']:
            assert lev['heldout_challenger']['action']==lev['chosen']['action']==5266
            assert lev['heldout_single_site']['action']==5265
            v={k:np.array(t) for k,t in lev['heldout'].items()}
            assert np.all(v['loss_chosen']==0)
            x,y=v['loss_single_site'],v['positive_gain']
            print(name,lev['samples_per_scramble'],'held-out percentage, LCB',100*x.mean()/y.mean(),100*fieller(x,y))
    p,dev,mech=[read(n) for n in ('shetkg_prod','fh_dev','v72_mech')]
    assert sum(a['count'] for a in p['missing_reports'])==5120
    main={'SHetKG',*(a['comparator'] for a in p['contrasts'])}
    cells=[r for r in p['cells'] if r['method'] in main]
    other=[r for r in p['cells'] if r['method'] not in main]
    for group,expect in zip([cells,other,dev['cells'],mech['cells']],[(289,720),(197,720),(328,1129),(61,330)]):
        count = Counter()
        for c in group:
            count[c['problem']]+=c['n_runs']
        numer=sum(round(c['n_runs']*c['b_ge2_positive_rate']) for c in group)
        assert (numer,sum(count.values()))==expect
        print('Shared failure, total, problems',expect,dict(count))
    assert sum(r['u_excl_mean']>0>r['u_cov_mean'] for r in cells)==8
    mg500=[c for c in cells if c['problem']=='Microgrid-BESS-24' and c['budget']==500]
    assert len(mg500)==6 and all(c['u_cov_mean']<0 for c in mg500)
    positive={c['method']:c['u_excl_mean'] for c in mg500 if c['u_excl_mean']>0}
    assert set(positive)=={'SHetKG','MORBO-c'}
    print('Positive exclusive means on MG at 500 calls', positive)
    for ds in (p,dev):
        rows=ds['contrasts']
        families=lambda r:(r['problem'],r['budget'])
        for _,family in groupby(sorted(rows,key=families),key=families):
            five=list(family)
            assert len(five)==5
            for key in ['u_excl','u_cov']:
                adj=0
                for j,r in enumerate(sorted(five,key=lambda r:r[key+'_p'])):
                    adj=min(1.,max(adj,(5-j)*r[key+'_p']))
                    assert abs(adj-r[key+'_holm'])<1.e-12
        print(ds['dataset'],len(rows),'opposite mean signs',sum(r['u_excl_diff']*r['u_cov_diff']<0 for r in rows),
              'rejections',sum(r['u_excl_holm']<=.05 for r in rows))
        assert all((r['u_excl_holm']<=.05)==(r['u_cov_holm']<=.05) for r in rows)
    for r in cells:
        if r['problem']=='ED-Staff-24' and r['method']=='BoTorch-qLogNEHVI':
            h=r['hv_mean']/(1.55*1.50)
            e=(h-r['u_excl_mean'])/3
            t=(h-r['u_cov_mean'])/3
            print("ED opposite signs",r['budget'],e/(h+e),t/(h+t))
    snaps=read('terminal_selectors')['snapshots']
    S=[r['selectors'] for r in snaps]
    for rule in ['mean_pareto','l2']:
        diff=np.array([s['w']['w']-s[rule]['w'] for s in S])
        print("W versus",rule,"wins, ties, larger reports",sum(diff>1.e-13),sum(abs(diff)<=1.e-13),
              sum(s['w']['size']>s[rule]['size'] for s in S))
    s=next(a['selectors'] for a in snaps if a['problem']=='Microgrid-BESS-24' and a['fraction']==.75)
    assert s['l2']['dominated_eligible']==0
    print("ND upper bound",s['w']['w']-s['l2']['w'])
    if src:
        check_typesetting(src,results,p,snaps,read('structural_theorems')['theorem4']['scaling'])


def check_typesetting(src,results,p,snaps,times):
    # Compare typeset numbers to stored summaries, rounding to the printed precision.
    import hashlib
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='a6bd83acb02d2ba4493d74d83d0b3d3363f0e441cc8d2464630f973e444216de', 'Pass the unmodified expanded Round 2 attachment or skip this argument.'
    lines=['']+src.read_text(encoding='utf-8').splitlines()
    def field(row):
        return [s.strip(' $\\') for s in lines[row].split('&')]
    def match(display,x):
        a=display.replace('\\%','').replace('\\times 10^{','e').replace('}','').strip()
        mant,_,exp=a.partition('e')
        digit=len(mant.partition('.')[2])
        assert abs(float(a)-x)<=.50001*10**(int(exp or 0)-digit),(display,x)
    def numbers(display):
        return re.findall(r'[+-]?\d+\.\d+(?:\\times 10\^{-\d+\})?',display)
    for i,targets in enumerate(results.values(),668):
        values=numbers(lines[i].split('&',1)[1])
        assert len(values)==len(targets)
        for item,v in zip(values,targets):
            match(item,v)
    for i in [*range(716,722),*range(723,729),*range(730,736),*range(738,744),*range(1579,1657)]:
        a=field(i)
        if len(a)!=7:
            continue
        problem='ED-Staff-24' if i<737 or 1578<i<1617 else 'Microgrid-BESS-24'
        r=next(v for v in p['cells'] if (v['problem'],v['budget'],v['method'])==(problem,int(a[1]),a[0]))
        for num,key in zip(a[2:5]+numbers(a[5]),['cvr_mean','u_excl_mean','u_cov_mean','redundancy_bonus_mean','redundancy_bonus_max']):
            match(num,r[key])
        match(a[6],100*r['b_ge2_positive_rate'])
    for i in range(1492,1528):
        a=field(i)
        if len(a)!=5:
            continue
        r=next(v for v in p['contrasts'] if (v['problem'],v['budget'],v['comparator'])==
               ('ED-Staff-24' if i<1509 else 'Microgrid-BESS-24',int(a[0]),a[1]))
        for col,key in zip(a[2:4],['u_excl','u_cov']):
            val,pval=numbers(col)
            match(val,r[key+'_diff'])
            match(pval,r[key+'_holm'])
        assert (a[-1]=='Yes')==r['sign_flip']
    for i in [*range(788,791),*range(793,797),*range(799,802),*range(1454,1473)]:
        a=field(i)
        if len(a) not in (11,17):
            continue
        problem='Microgrid-BESS-24' if i<=790 or 1453<i<=1458 else 'ED-Staff-24' if i<=796 or 1460<i<=1465 else 'Het-RZDT2'
        r=next(v for v in snaps if (v['problem'],v['fraction'])==(problem,float(a[0])))
        assert int(a[1])==r['n_eligible']
        rest=a[2:]
        for key in ['mean_pareto','l2','w']:
            cols=['size','w','dominated_eligible','dominated_safer','wall_ms']
            if len(a)==11:
                cols=cols[:2]+([] if key=='mean_pareto' else ['dominated_safer'])+(['wall_ms'] if key=='w' else [])
            for col in cols:
                match(rest.pop(0),r['selectors'][key][col])
        assert not rest
    for i in [*range(1546,1552),*range(1553,1559)]:
        a=field(i)
        r=next(v for v in times if (v['geometry'],v['m'])==('chain' if i<1552 else 'cloud',int(a[1])))
        for s,key in zip(a[2:],['l2_cubic_ms','l2_fast_ms','w_ms','max_l2_deletion_error']):
            if r[key] is None:
                assert s=='Unmeasured'
            else:
                match(s,r[key])
    for i in [1428,1429,1430]:
        g,t,d,mix=map(float,field(i)[1:5])
        assert abs(t-g-d)<.00015 and abs(-np.logaddexp(-g,-t)+math.log(2)-mix)<.00011
    print("Printed numbers checked in Tables 3–5 and D.1–D.5. D.1 is an arithmetic check only.")


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError("Use Python without -O so assertions are enabled")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('expanded_source',nargs='?',type=Path)
    args=parser.parse_args()
    root=args.checkout
    if (root/'s_hetmoo_2026').is_dir():
        root=root/'s_hetmoo_2026'
    check_normal()
    evidence(root,args.expanded_source)
    check_revision_math()
    verify_hull_use(root)
    probe_dp(root)
    print("All checks passed.")
