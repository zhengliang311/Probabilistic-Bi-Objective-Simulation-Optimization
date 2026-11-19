"""Read-only independent preparation audit; no response draws or CDF reruns."""
from fractions import Fraction as F
from itertools import product, combinations
from pathlib import Path
from math import isqrt, sqrt, isclose
import datetime
import hashlib
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/medium_budget_development'
OUTPUT = ROOT/'reviews/medium_budget_pre_execution_audit.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((SOURCE/name).read_text(encoding='utf-8'))


def bounds(row):
    lo, hi = map(F, row)
    assert 0 <= lo <= hi <= 1
    return lo, hi


def public_formula(row):
    a, r, b, d, h = row
    return (F(-100+3*a-6*r-5*b-4*d-3*h, 200),
            F(208+4*a-a*a-8*r-6*b-7*d-4*h, 400),
            (F(24+55*a+12*r+8*b+8*d+6*h, 400),
             F(244-55*a+8*r+12*b+6*d+8*h, 400)))


def truth_keys(means, scales, theta, variance, zlo, zhi):
    # Independent rational square-root enclosure, then UNSQUARED signed risk.
    denominator = 10**50
    integer_root = isqrt(variance.numerator*denominator**2//variance.denominator)
    low = F(integer_root, denominator)
    high = low if low*low == variance else F(integer_root+1, denominator)
    assert low*low <= variance <= high*high
    safe, possible = [], []
    for key, (m, s) in enumerate(zip(means, scales)):
        lower, upper = m+theta+zlo*s*low, m+theta+zhi*s*high
        if upper <= 0:
            safe.append(key)
        if lower <= 0:
            possible.append(key)
    assert safe == possible
    return tuple(safe)


def optimum(objectives, eligible):
    # Full integer-grid frontier, independent exhaustive portfolio maximizer.
    by_pair = {}
    for key in eligible:
        pair = tuple(int(value*400) for value in objectives[key])
        assert tuple(F(v, 400) for v in pair) == objectives[key]
        by_pair[pair] = min(key, by_pair.get(pair, key))
    by_x = {}
    for (x, y), key in by_pair.items():
        by_x[x] = min((y, key), by_x.get(x, (y, key)))
    frontier = sorted((key, x, y) for x, (y, key) in by_x.items()
                      if not any(xx < x and yy <= y for xx, (yy, _) in by_x.items()))
    value, selected, inspected = 0, (), 1
    for size in (1, 2, 3):
        for portfolio in combinations(frontier, size):
            area = 0
            for count in range(1, size+1):
                for overlap in combinations(portfolio, count):
                    area += (-1)**(count+1)*(400-max(p[1] for p in overlap))*(400-max(p[2] for p in overlap))
            keys = tuple(p[0] for p in portfolio)
            if area > value or area == value and keys < selected:
                value, selected = area, keys
            inspected += 1
    return F(value, 160000), selected, len(frontier), inspected


def check_nct(record, n, precision, scale, z):
    degrees = n-1
    assert record['degrees'] == degrees and record['verified'] is True
    assert F(record['target']) == F(39,40) and record['proved_below_target'] is False
    squared = (z*scale)**2*precision
    assert F(record['noncentrality_squared_exact']) == squared
    a_lo, a_hi = map(F, record['noncentrality_interval'])
    assert 0 <= a_lo <= a_hi and a_lo*a_lo <= squared <= a_hi*a_hi
    assert F(record['critical_upper']) > 0
    assert record['max_bins'] == 8192
    qlo, qhi = map(F, record['domain'])
    assert (qlo, qhi) == (F(degrees,4), F(4*degrees))
    leaves, trace = record['leaves'], record['split_trace']
    assert len(leaves) == record['bins'] == len(trace)+1 <= 8192
    live = {0: (qlo, qhi)}
    for split in trace:
        left, right, middle = map(F, (split['left'], split['right'], split['midpoint']))
        assert live.pop(split['parent_id']) == (left, right)
        assert middle == (left+right)/2
        ids = split['children_ids']
        assert len(ids) == len(set(ids)) == 2 and all(i not in live for i in ids)
        live[ids[0]], live[ids[1]] = (left, middle), (middle, right)
    total_lo = total_hi = mass_lo = mass_hi = F(0)
    cursor = qlo
    for leaf in leaves:
        left, right = map(F, (leaf['left'], leaf['right']))
        assert live.pop(leaf['id']) == (left, right)
        assert left == cursor and left < right
        cursor = right
        ml, mu = bounds(leaf['chi_square_mass_interval'])
        ll, lu = bounds(leaf['normal_left_interval'])
        rl, ru = bounds(leaf['normal_right_interval'])
        assert ll <= rl and lu <= ru
        lo, hi = ml*ll, mu*ru
        assert lo == F(leaf['contribution_lower_exact'])
        assert hi == F(leaf['contribution_upper_exact'])
        total_lo += lo
        total_hi += hi
        mass_lo += ml
        mass_hi += mu
    assert not live and cursor == qhi
    tail = F(record['lower_tail_mass_upper_exact'])+F(record['upper_tail_mass_upper_exact'])
    assert tail == F(record['omitted_tail_upper_exact']) >= 0
    assert F(record['omitted_tail_lower']) == 0
    assert mass_lo <= 1 <= mass_hi+tail
    assert F(record['cdf_lower']) == max(F(0), total_lo) >= F(39,40)
    assert F(record['cdf_upper']) == min(F(1), total_hi+tail)
    assert F(record['cdf_lower']) <= F(record['cdf_upper'])
    attempts = record['attempts']
    assert len(attempts) == 1  # all six succeeded on the first declared padding
    assert F(record['critical_padding']) == F(attempts[0]['padding']) == F(1,100)
    assert F(record['critical_upper'])-F(record['candidate_base_exact']) == F(1,100)
    assert (F(record['candidate_base_exact'])*10**8).denominator == 1
    assert attempts[0]['verified'] is True and attempts[0]['bins'] == len(leaves)
    assert F(attempts[0]['cdf_lower']) == total_lo
    assert F(attempts[0]['cdf_upper']) == min(F(1), total_hi+tail)
    return {'budget': n, 'scale_exact': str(scale), 'critical_upper_exact': record['critical_upper'],
            'cdf_lower_exact': record['cdf_lower'], 'lower_minus_target_exact': str(total_lo-F(39,40)),
            'leaves': len(leaves), 'split_trace_entries': len(trace),
            'omitted_tail_upper_exact': str(tail), 'noncentrality_binding': 'z_high^2 * full_public_endpoint_scale^2 * fixed_prefix_precision'}


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    protocol, ready, calibration, geometry = map(read, ('protocol.json','ready.json','calibration.json','geometry.json'))
    information = read('information.json')
    assert ready['raw_calls'] == 0
    assert not any((SOURCE/name).exists() for name in ('started.json','events.jsonl','results.json','summary.json','failure.json'))
    assert ready['source_hashes'] == protocol['source_hashes']
    for name, digest in ready['input_hashes'].items():
        assert sha(SOURCE/name) == digest
    assert set(ready['input_hashes']) == {'protocol.json','calibration.json','information.json','geometry.json'}
    expected_snapshots = set()
    for name, digest in ready['source_hashes'].items():
        assert sha(ROOT/name) == sha(SOURCE/'source_snapshot'/name) == digest
        expected_snapshots.add(name)
    actual_snapshots = {str(p.relative_to(SOURCE/'source_snapshot')).replace('\\','/')
                        for p in (SOURCE/'source_snapshot').rglob('*') if p.is_file()}
    assert actual_snapshots == expected_snapshots
    public = protocol['public_problem']
    controls = tuple(product(range(5), repeat=5))
    assert public['controls'] == [list(row) for row in controls]
    formulas = tuple(map(public_formula, controls))
    means, scales, objectives = tuple(zip(*formulas))
    assert tuple(map(F, public['means'])) == means
    assert tuple(map(F, public['scales'])) == scales
    assert tuple(tuple(map(F, p)) for p in public['objectives']) == objectives
    assert len(set(formulas)) == 3125
    assert tuple(map(F,public['theta_bounds'])) == (F(-1,5),F(3,10))
    assert tuple(map(F,public['variance_bounds'])) == (F(1,2),F(8,5)) and public['capacity'] == 3
    order = tuple(map(int,np.random.Generator(np.random.PCG64(np.random.SeedSequence([20260909,3125,5]))).permutation(3125)))
    assert list(order) == protocol['order'] and len(set(order)) == 3125
    assert protocol['budgets'] == [60,240,960] and protocol['seeds'] == list(range(64))
    worlds = ((F(-1,20),F(1)),(F(1,10),F(1)),(F(1,5),F(1)))
    assert tuple(tuple(map(F,p)) for p in protocol['fixed_worlds']) == worlds
    assert tuple(map(F,protocol['rhos'])) == (F(1,2),F(4,5),F(9,10),F(1))
    assert protocol['methods'] == ['student_chi_square_rectangle','endpoint_noncentral_t_band']
    assert (protocol['expected_runs'],protocol['expected_method_budget_records'],protocol['expected_raw_calls']) == (192,1152,184320)
    assert protocol['external_evaluation_simulations'] == 0
    assert F(protocol['beta']) == F(9,10) and F(protocol['delta']) == F(1,20)
    assert 'world_index,seed' in protocol['raw_rng'] and 'independent' in protocol['raw_rng']
    nct_checks, information_checks = [], []
    assert set(calibration) == {'60','240','960'}
    assert [r['budget'] for r in information] == [60,240,960]
    z = F('1.281551565545')
    for n, info in zip((60,240,960), information):
        precision = sum((1/scales[key]**2 for key in order[:n]),F(0))
        entry = calibration[str(n)]
        assert entry['sample_size'] == n and F(entry['precision_exact']) == F(info['precision_exact']) == precision
        assert isclose(info['fraction_of_domain'], n/3125, rel_tol=0, abs_tol=1e-15)
        assert isclose(info['theta_sd_at_v1'], 1/sqrt(float(precision)), rel_tol=1e-14)
        assert isclose(info['variance_estimator_coefficient_of_variation'],sqrt(2/(n-1)),rel_tol=1e-14)
        assert isclose(info['fisher_information_theta_at_v1'],float(precision),rel_tol=1e-14)
        assert info['fisher_information_variance_at_v1'] == n/2
        assert F(info['observed_min_scale']) == min(scales[k] for k in order[:n])
        assert F(info['observed_max_scale']) == max(scales[k] for k in order[:n])
        rect = entry['rectangle']
        assert rect['verified'] is True and rect['degrees'] == n-1 and rect['sample_size'] == n
        assert F(rect['student_upper']) > 0 and F(rect['chi_square_lower']) > 0
        assert bounds(rect['student_cdf_interval'])[0] >= F(39,40)
        assert bounds(rect['chi_square_cdf_interval'])[1] <= F(1,40)
        assert F(rect['z_plus']) == z and bounds(rect['z_plus_cdf_interval'])[0] >= F(9,10)
        assert F(rect['one_sided_error']) == F(1,40) and F(rect['fixed_look_total_error']) == F(1,20)
        assert set(entry['endpoint']) == {'minimum_scale','maximum_scale'}
        for label,s in (('minimum_scale',min(scales)),('maximum_scale',max(scales))):
            check = check_nct(entry['endpoint'][label],n,precision,s,z)
            nct_checks.append({'endpoint':label,**check})
        information_checks.append({'budget':n,'precision_exact':str(precision),'fraction_exact':str(F(n,3125))})
    assert geometry['all_designs_examined'] == 3125 and geometry['simulator_calls'] == 0
    assert geometry['oracle_role'] == 'evaluation_only'
    geometry_checks = []
    original_records = [geometry['prior']]+geometry['worlds']
    expected_values = [F(31707,160000),F(5367,10000),F(16749,40000),F(11041,32000)]
    parameter_rows = [(F(3,10),F(8,5))]+list(worlds)
    for index,(record,(theta,variance),expected) in enumerate(zip(original_records,parameter_rows,expected_values)):
        assert F(record['theta']) == theta and F(record['variance']) == variance
        eligible = truth_keys(means,scales,theta,variance,F('1.281551565544'),z)
        assert record['feasible_keys'] == record['possibly_feasible_keys'] == list(eligible)
        assert record['uncertain_keys'] == []
        value,keys,count,portfolios = optimum(objectives,eligible)
        assert value == F(record['optimum_lower_exact']) == F(record['optimum_upper_exact']) == expected > 0
        assert list(keys) == record['optimizer_keys']
        check = {'identity':'prior' if index==0 else f'world{index-1}', 'feasible_count':len(eligible),
                 'frontier_count':count,'exhaustive_portfolios_checked':portfolios,'optimum_exact':str(value),'optimizer_keys':list(keys)}
        if index:
            assert record['world_index'] == index-1
            assert F(record['prior_relative_hypervolume_exact']) == expected_values[0]/value
            assert len(record['margin_restricted_optima']) == 2
            margin_checks = []
            for margin,mrow in zip((F(1,50),F(1,20)),record['margin_restricted_optima']):
                assert F(mrow['additional_quantile_margin']) == margin
                meligible = truth_keys(means,scales,theta+margin,variance,F('1.281551565544'),z)
                mv,mkeys,mfront,mport = optimum(objectives,meligible)
                assert mv == F(mrow['optimum_lower_exact']) == F(mrow['optimum_upper_exact'])
                assert mrow['uncertain_count'] == 0 and mrow['optimizer_keys'] == list(mkeys)
                margin_checks.append({'additional_quantile_margin_exact':str(margin),'optimum_exact':str(mv),
                                      'frontier_count':mfront,'exhaustive_portfolios_checked':mport})
            check['additional_quantile_margin_checks'] = margin_checks
        geometry_checks.append(check)
    assert not (SOURCE/'started.json').exists(), 'Study began while this pre-execution check was running'
    result = {'status':'passed','checked_at_utc':started,'source_directory':str(SOURCE),
              'protocol_sha256':sha(SOURCE/'protocol.json'),'ready_sha256':sha(SOURCE/'ready.json'),
              'input_hashes':ready['input_hashes'],'source_hashes':ready['source_hashes'],
              'current_and_snapshot_sources_checked':len(expected_snapshots),'complete_controls_checked':3125,
              'fixed_worlds':3,'seeds_per_world':64,'budgets':[60,240,960],'expected_raw_calls':184320,
              'raw_response_records_present':0,'geometry_checks':geometry_checks,'information_checks':information_checks,
              'noncentral_t_checks':nct_checks,'nct_leaves_reaggregated':sum(r['leaves'] for r in nct_checks),
              'nct_splits_checked':sum(r['split_trace_entries'] for r in nct_checks),
              'scope':'Saved reliable distribution intervals were checked and exactly reaggregated; no CDF rerun, no simulator, no raw response, no fitted inference or performance panel executed by this audit.',
              'limitations':['Primitive CDF enclosures rely on separately reviewed source arithmetic; this audit reaggregates all stored leaves and tails rather than recomputing distributions.',
                             'Quantile margins .02/.05 are response-quantile margins, not probability increments kappa.',
                             'Two-parameter known-shape development; not an unknown high-dimensional learning benchmark.'],
              'audit_source_sha256':sha(Path(__file__))}
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'passed','output':str(OUTPUT),'geometry':geometry_checks,
                      'nct_leaves_reaggregated':result['nct_leaves_reaggregated']},ensure_ascii=False))


if __name__ == '__main__':
    main()
