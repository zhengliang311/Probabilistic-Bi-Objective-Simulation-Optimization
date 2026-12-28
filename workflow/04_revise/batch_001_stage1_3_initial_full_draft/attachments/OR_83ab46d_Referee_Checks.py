"""Independent offline tests for the Pareto recommendation manuscript.

Usage
    python -B OR_83ab46d_Referee_Checks.py PATH_TO_REPOSITORY

Use a trusted checkout of 83ab46def81301214a965ff372ac8d255e7dd361.
Requires Python 3.10+, NumPy and SciPy. Tested with NumPy 2.3.5 and SciPy 1.17.
Loads only the two optimization modules and the stored JSON summaries. Does
not run simulators, resample acquisition menus, fit models or call Lean.
The scalar precision probes are diagnostics, so the script also works after
a fix. All ordinary tests raise on disagreement. Run without -O.
"""
import argparse
import importlib.util
import json
import math
import sys
from itertools import combinations, combinations_with_replacement, product, groupby
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ndtr, ndtri
from scipy.stats import t


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def direct(sites, beta):
    """Enumerate strict reports. Score every cell without either recurrence.

    Sites are dyadic triples. On each cell the last two sorted covering
    indices give the two pricing witnesses. Dyadic inputs here keep all
    totals exact in binary64.
    """
    c = 1 - beta
    ids = sorted((i for i, (x, y, p) in enumerate(sites)
                  if x < 1 and y < 1 and p >= c), key=lambda i: sites[i][0])
    totals = {}
    for size in range(len(ids)+1):
        for s in combinations(ids, size):
            if any(sites[i][0] >= sites[j][0] or sites[i][1] <= sites[j][1]
                   for i, j in zip(s, s[1:])):
                continue
            xs, ys = [sorted({1, *(sites[i][d] for i in s)}) for d in (0, 1)]
            w = leg = neutral = exc = 0.
            for (x, x1), (y, y1) in product(zip(xs, xs[1:]), zip(ys, ys[1:])):
                ps = [sites[i][2] for i in s if sites[i][0] <= x and sites[i][1] <= y]
                if not ps:
                    continue
                area = (x1-x)*(y1-y)
                q = (max(ps)-c)/beta
                q2 = (max(ps[-2:])-c)/beta
                w += q * area
                neutral += q2 * area
                exc += (max(ps) if len(ps)>1 else q) * area
                leg += (max(ps[-2:]) if len(ps)>1 else q) * area
            assert exc - leg == beta*(w-neutral) and w >= neutral
            assert leg - neutral == exc - w + c*(w-neutral)
            totals[s] = (w, leg, neutral, exc)
    return totals


def small_cases(cov, legacy):
    grid = [*product((-.5, 0., .5), repeat=2), (1., -.5)]
    alphabet = [(x,y,p) for (x,y),p in product(grid, (0., .75, 1.))]
    cases = deletions = 0
    for size in range(4):
        for sites in combinations_with_replacement(alphabet, size):
            for beta in (.25, 1.):
                f = np.array([u[:2] for u in sites], float).reshape(-1, 2)
                p = np.array([u[2] for u in sites], float)
                totals = direct(sites, beta)
                sw = cov.solve_coverage_all_deletions(f,p,beta)
                sl = legacy.solve_robust_pareto_all_deletions(f,p,beta)
                for column, sol, value in ((0,sw,sw.value),(1,sl,sl.lower)):
                    assert totals[tuple(sol.indices)][column] == value
                    assert value == max(row[column] for row in totals.values())
                    for i in range(size):
                        d = max(row[column] for s,row in totals.items() if i not in s)
                        assert d == sol.deletion_values[i]
                    for i,j in combinations(range(size),2):
                        no_pair = max(row[column] for s,row in totals.items()
                                      if i not in s or j not in s)
                        assert no_pair == max(sol.deletion_values[i],sol.deletion_values[j])
                cases += 1
                deletions += size
    assert (cases, deletions) == (10912,31680)
    print('Dyadic archive-price cases and deletions per objective',cases,deletions)
    z = direct(((0.,.5,.75),(.5,0.,.75),(0.,0.,51/64)),.25)
    assert z[0,1][1] == z[2,][1] == 3/16
    assert z[0,1][2] == 0 and z[2,][2] == 3/16
    # On this three-site report, the two-witness discount includes truncation.
    y = direct(((0.,.5,1.),(.25,.25,.75),(.5,0.,.75)),.25)[0,1,2]
    assert y[0] > y[2] and y[1]-y[2] > y[3]-y[0]
    print('Triple (W, L2, neutral, sharp exclusive)', y)


def scaling_branches(legacy):
    """Recreate the 12 Table D.4 inputs from structural_theorems._scaling.

    Count the actual CHT branch. This diagnoses the method comparison,
    without attempting to replicate wall times or infer historical traces.
    """
    rng = np.random.default_rng(1705)
    real_hull = legacy._hull
    calls = []
    def record(slopes, intercepts, queries):
        calls.append((len(slopes), len(queries)))
        return real_hull(slopes, intercepts, queries)
    legacy._hull = record
    try:
        for m in (25,50,100,200,400,600):
            x = np.arange(1,m+1)/(m+1)
            cases = [('chain', np.column_stack((x,1-x))), ('cloud',rng.random((m,2)))]
            for label,f in cases:
                p = rng.uniform(.75,1.,m)
                calls.clear()
                a = legacy.solve_robust_pareto_all_deletions(f,p)
                b = legacy.solve_robust_pareto_cubic(f,p)
                err = np.max(np.abs(a.deletion_values-b.deletion_values))
                assert abs(a.lower-b.lower)<1e-12 and err<1e-12
                print('Table D.4 replay, size, type, hull calls, max deletion error',
                      m,label,len(calls),err)
    finally:
        legacy._hull = real_hull


def large_cases(legacy):
    rng = np.random.default_rng(720)
    real_hull = legacy._hull
    calls = deletions = 0
    def check_hull(slopes, intercepts, queries):
        nonlocal calls
        vals, ids = real_hull(slopes, intercepts, queries)
        direct_max = (queries[:,None]*slopes + intercepts).max(axis=1)
        np.testing.assert_array_equal(vals,direct_max)
        calls += 1
        return vals,ids
    legacy._hull = check_hull
    try:
        for m in (140,180,194):
            for k in range(8):
                f = np.column_stack([np.arange(m),np.arange(m)[::-1]])
                if k % 2:
                    f += rng.integers(-1,2,size=f.shape)
                f = f.astype(float)/1024
                p = .75 + rng.integers(0,4,m)/16
                perm = rng.permutation(m)
                a = legacy.solve_robust_pareto_all_deletions(f[perm],p[perm])
                b = legacy.solve_robust_pareto_cubic(f[perm],p[perm])
                assert a.lower == b.lower
                np.testing.assert_array_equal(a.deletion_values,b.deletion_values)
                deletions += m
    finally:
        legacy._hull = real_hull
    assert calls > 0
    print('Dense L2 deletions versus cubic, hull calls versus direct maxima', deletions,calls)


def precision(cov,legacy):
    f = np.array([[0.,.25],[.25,0.]])
    p = np.array([.899999985]*2)
    b = np.float32(.1)
    assert np.all(p < 1-float(b))
    print('NumPy',np.__version__,'Expected value 0 for both scalar types')
    for beta in (b,float(b)):
        vals = [legacy.solve_robust_pareto_all_deletions(f,p,beta).lower,
                legacy.solve_robust_pareto_cubic(f,p,beta).lower,
                float(legacy.solve_robust_pareto_batch(f[None],p[None],beta)[0]),
                cov.solve_coverage_all_deletions(f,p,beta).value]
        print('beta type, cutoff, (fast, cubic, batch, W)',type(beta),float(1.-beta),vals)
    print('Unit rectangle, certain site at beta=1e-17, expected W=1, observed',
          cov.solve_coverage_all_deletions([[0.,0.]],[1.],1e-17).value)


def check_regret(data):
    c = .75
    zc = ndtri(c)
    eta = .24
    I = .16
    def integral(fn, cuts):
        points = [-12., *sorted(set(v for v in cuts if -12.<v<12.)),12.]
        return sum(quad(lambda z: fn(z)*math.exp(-z*z/2)/math.sqrt(2*math.pi),
                        a,b,epsabs=2e-15,epsrel=2e-13)[0]
                   for a,b in zip(points,points[1:]))
    errors = []
    for key in ('fixed_correlation','vanishing_correlation'):
        for row in data['theorem2'][key]:
            r = row['r']
            a = r if key.startswith('fixed') else r*r
            cut = lambda v: a/v-zc*v/(1+math.sqrt(1-v*v))
            ca,cb = cut(a),cut(r)
            def value(z):
                pa,pb = [ndtr((zc-a+v*z)/math.sqrt(1-v*v)) for v in (a,r)]
                qa,qb = 4*(pa-c),4*(pb-c)
                candidates = [0.,eta*qa,eta*qb]
                if z >= max(ca,cb):
                    candidates.append((eta-I)*(qa+qb)+I*max(pa,pb))
                return max(candidates)
            gb = integral(value,[ca,cb])
            zd = ndtri(c+math.sqrt(r)/4)
            gd = integral(lambda z: eta*max(0.,4*ndtr((zd+r*z)/math.sqrt(1-r*r))-3),
                          [(zc*math.sqrt(1-r*r)-zd)/r])
            errors += [abs(gb-row['coupled_b']),abs(gd-row['alternative_d'])]
            assert abs(1-gd/max(gb,gd)-row['relative_loss']) < 1e-11
    assert max(errors)<2e-12
    print('Eight Gaussian settings, maximum absolute gain discrepancy',max(errors))


def evidence(folder):
    def get(name):
        return json.loads((folder/(name+'.json')).read_text(encoding='utf-8'))
    check_regret(get('structural_theorems'))
    ab = get('attribution_mg')
    base = ab['pre_state']
    for level in ab['levels']:
        r = {k:np.array(v)*1e6 for k,v in level['raw'].items()}
        d = {k:r[k+'_226']-r[k+'_1755'] for k in ('leg','locked','neu','w')}
        d['ban'] = d['leg']-r['pair_226']
        print('Table 3, units of 1e-6, samples per scramble',level['samples_per_scramble'])
        for key,x in d.items():
            margin = t.ppf(.95,len(x)-1)*x.std(ddof=1)/math.sqrt(len(x))
            print(key,'estimate and nominal one-sided endpoint',
                  round(x.mean(),6),round(x.mean()-math.copysign(margin,x.mean()),6))
        for key in ('ban','locked','neu','w','share'):
            num,den = ((r['pair_226'],r['leg_226']) if key=='share'
                       else (d['leg']-d[key],d['leg']))
            def pivot(v):
                return v.mean()-t.ppf(.95,len(v)-1)*v.std(ddof=1)/math.sqrt(len(v))
            assert pivot(den)>0
            ratio = num.mean()/den.mean()
            lower = brentq(lambda x: pivot(num-x*den),-1,3)
            print('Removed percent and Fieller lower endpoint',key,
                  round(100*ratio,6),round(100*lower,6))
        # S0 and post-draw S are legacy optimizers. Write delta=W(S)-N(S).
        # 0 <= delta <= W* - N(S). For actions A,B with costs 1,2 the
        # delta contrast is E[delta_A] - E[delta_B]/2 - delta_0/2.
        gap0 = (base['w']-base['locked'])*1e6
        hi = gap0 + r['w_226'] - r['locked_226']
        lo = -gap0 - (r['w_1755']-r['locked_1755'])
        assert np.all(hi>=0) and np.all(lo<=0)
        bmin = d['leg']-d['locked']-.75*hi
        bmax = d['leg']-d['locked']-.75*lo
        print('Sharp bonus contrast outer bounds on the saved grid',bmin.mean(),bmax.mean())
        print('Lower endpoint divided by legacy estimate',bmin.mean()/d['leg'].mean())
        print('Locked W contrast outer bounds',(d['locked']+lo).mean(),(d['locked']+hi).mean())
    menu = get('full_menu_MG_frac1_ranks')
    assert [z['action'] for z in menu['sharp_w']['top20']] == [
            z['action'] for z in menu['neutral_l2']['top20']]
    for key in ('sharp_w','neutral_l2'):
        menu_full = get('full_menu_MG_frac1_'+key)
        held = menu_full['fractions'][0]['levels'][-1]['heldout']
        assert np.all(np.array(held['loss_chosen'])==0)
        print(key,'first 2 stored action IDs and held-out local relative loss',
              [z['action'] for z in menu[key]['top20'][:2]],
              np.mean(held['loss_single_site'])/np.mean(held['positive_gain']))
    count = positive = 0
    for name in ('shetkg_prod','fh_dev','v72_mech'):
        obj = get(name)
        cells = obj['cells']
        count += sum(x['n_runs'] for x in cells)
        positive += sum(round(x['n_runs']*x['b_ge2_positive_rate']) for x in cells)
        assert all(abs(x['u_excl_mean']-x['u_cov_mean']-x['redundancy_bonus_mean'])<1e-12
                   for x in cells)
        rows = obj['contrasts']
        group = lambda r:(r['problem'],r['budget'])
        for _,pairs in groupby(sorted(rows,key=group),key=group):
            pairs = list(pairs)
            assert len(pairs)==5
            for metric in ('u_excl','u_cov'):
                adj = 0.
                for i,z in enumerate(sorted(pairs,key=lambda z:z[metric+'_p'])):
                    adj = max(adj,min(1.,(5-i)*z[metric+'_p']))
                    assert abs(adj-z[metric+'_holm'])<1e-12
        sets = [{i for i,row in enumerate(rows) if row[k+'_holm']<=.05}
                for k in ('u_excl','u_cov')]
        assert sets[0]==sets[1]
        print(name,'contrasts, sign reversals, unchanged rejection count',len(rows),
              sum(x['u_excl_diff']*x['u_cov_diff']<0 for x in rows),len(sets[0]))
        if name=='shetkg_prod':
            planned = [x for x in cells if x['method'] in
                       {'SHetKG',*(r['comparator'] for r in rows)}]
            assert len(planned)==36 and all(x['n_runs']==20 for x in planned)
            for problem in ('ED-Staff-24','Microgrid-BESS-24'):
                part = [x for x in planned if x['problem']==problem]
                print(problem,'shared among 360 and mean crossings',
                      sum(round(x['b_ge2_positive_rate']*20) for x in part),
                      sum(x['u_cov_mean']<0<x['u_excl_mean'] for x in part))
    assert (count,positive)==(2899,875)
    print('Reports, positive',count,positive)
    snaps = get('terminal_selectors')['snapshots']
    assert len(snaps)==15
    for k in ('mean_pareto','l2','w'):
        print(k,'dominated, safer',*[sum(x['selectors'][k][field] for x in snaps)
                for field in ('dominated_eligible','dominated_safer')])
    wins = 0
    for x in snaps:
        mp,leg,w = [x['selectors'][k] for k in ('mean_pareto','l2','w')]
        assert w['w']>=max(leg['w'],mp['w'])-1e-14
        wins += w['w']>mp['w']+1e-14
        if x['problem']=='Microgrid-BESS-24' and x['fraction']==.75:
            assert leg['dominated_eligible']==0
            gap = w['w']-leg['w']
            print('MG .75 upper bound and percentage',gap,100*gap/(w['w']-mp['w']))
    print('Strict improvements over Mean-Pareto',wins)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required. Remove -O.')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path,help='Repository root or s_hetmoo_2026 directory')
    root = ap.parse_args().root
    if (root/'s_hetmoo_2026').is_dir():
        root = root/'s_hetmoo_2026'
    cov = module(root/'s_hetmoo_cov/coverage_dp.py')
    legacy = module(root/'s_hetmoo_v8/pareto_dp_v8.py')
    small_cases(cov,legacy)
    scaling_branches(legacy)
    large_cases(legacy)
    precision(cov,legacy)
    evidence(root/'s_hetmoo_cov/verification')


if __name__=='__main__':
    main()
