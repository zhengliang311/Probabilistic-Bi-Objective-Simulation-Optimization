"""Independent audit of the new-noise paired fixed-order comparison.

No production inference, recommendation, simulator, or RNG is imported/called.
Old response/statistic preparation entry points are never used. Pure, frozen
independent LR audit helpers are reused only after their source hashes match.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import importlib.util
from itertools import product
import json
import math
from pathlib import Path
import time

import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
METHODS = ('existing_fixed_order', 'greedy_information_order')
BUDGETS = (60, 240, 960)
RHOS = ('1/2', '4/5', '9/10', '1')
PURE_DEPENDENCIES = {
    'reviews/audit_regression_lr_output.py':
        'cb8f30540f3442880591285918a221fde949f0edb632a86008183c0f9327650d',
    'reviews/audit_regression_information_output.py':
        'e4d8175a7e8c539487a2ca1c2ea069eedb292bd170136125ed60e37b7c0244c1',
    'reviews/audit_medium_budget_pre_execution.py':
        'e37f94e437b923ce66fd03994bb7c208dc79ee4e321bb9c7660853d4e11d115b',
}
mp.mp.dps = 90


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode('utf-8')).hexdigest()


def serial(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, mp.mpf):
        return mp.nstr(value, 70)
    if isinstance(value, dict):
        return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [serial(v) for v in value]
    return value


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as handle:
        json.dump(serial(value), handle, ensure_ascii=False, indent=2, allow_nan=False)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def independent_lr_helpers():
    for relative, expected in PURE_DEPENDENCIES.items():
        assert sha(ROOT / relative) == expected, ('Changed independent helper', relative)
    spec = importlib.util.spec_from_file_location('frozen_independent_lr_performance_helpers',
                                                ROOT / 'reviews/audit_regression_lr_output.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inverse(matrix):
    """Exact independent elimination, with no production matrix routines."""
    n = len(matrix)
    rows = [[F(x) for x in row] + [F(i == j) for j in range(n)]
            for i, row in enumerate(matrix)]
    for j in range(n):
        pivot = next((i for i in range(j, n) if rows[i][j]), None)
        assert pivot is not None, 'Rank-deficient public design'
        rows[j], rows[pivot] = rows[pivot], rows[j]
        factor = rows[j][j]
        rows[j] = [x / factor for x in rows[j]]
        for i in range(n):
            if i != j and rows[i][j]:
                factor = rows[i][j]
                rows[i] = [x - factor * y for x, y in zip(rows[i], rows[j])]
    return tuple(tuple(row[n:]) for row in rows)


def public_formula():
    features, scales, objectives = [], [], []
    for a, r, b, d, h in product(range(5), repeat=5):
        features.append(tuple(map(F, (1, F(a, 4), F(r, 4), F(b, 4), F(d, 4), F(h, 4)))))
        scales.append(F(208 + 4*a - a*a - 8*r - 6*b - 7*d - 4*h, 400))
        objectives.append((F(24 + 55*a + 12*r + 8*b + 8*d + 6*h, 400),
                           F(244 - 55*a + 8*r + 12*b + 6*d + 8*h, 400)))
    assert len(features) == 3125 and min(scales) > 0
    return tuple(features), tuple(scales), tuple(objectives)


def geometry(features, covariance):
    result = []
    for phi in features:
        h = sum((phi[i] * covariance[i][j] * phi[j] for i in range(6) for j in range(6)), F(0))
        w = sum((covariance[0][j] * phi[j] for j in range(6)), F(0))
        slope = sum((phi[i] * covariance[i][j] * phi[j] for i in range(1, 6) for j in range(1, 6)), F(0))
        conditional = h - w*w/covariance[0][0]
        assert h > 0 and slope >= 0 and conditional >= 0
        result.append((h, w, slope, conditional))
    return tuple(result)


def public_design(features, scales, keys):
    keys = tuple(keys)
    assert len(set(keys)) == len(keys) and all(type(k) is int and 0 <= k < len(features) for k in keys)
    matrix = tuple(tuple(sum((features[k][i]*features[k][j]/scales[k]**2 for k in keys), F(0))
                         for j in range(6)) for i in range(6))
    covariance = inverse(matrix)
    return {'keys': keys, 'features': features, 'matrix': matrix,
            'inverse': covariance, 'geometry': geometry(features, covariance)}


def public_bundle_check(model, orders, prepared, calibration, *, reconstruct=True):
    """Only public design/calibration inputs: no old or new fitted statistic."""
    features, scales, objectives = public_formula()
    assert tuple(tuple(map(F, row)) for row in model['features']) == features
    assert tuple(map(F, model['scales'])) == scales
    assert tuple(tuple(map(F, row)) for row in model['objectives']) == objectives
    assert tuple(map(F, model['offsets'])) == (F(0),)*3125
    assert tuple(map(F, model['intercept_bounds'])) == (F(-7, 10), F(-1, 5))
    assert tuple(map(F, model['variance_bounds'])) == (F(1, 2), F(8, 5))
    assert model['capacity'] == 3 and model['regression_rank'] == 6 and model['slope_domain'] == 'R^5'
    assert model['reference'] == ['1', '1']
    assert model['public_identity'] == digest({k: v for k, v in model.items() if k != 'public_identity'})
    assert set(orders) == set(METHODS) and set(prepared) == set(METHODS)
    designs = {}
    for method in METHODS:
        order = tuple(orders[method])
        assert len(order) == len(set(order)) == 960 and all(type(k) is int and 0 <= k < 3125 for k in order)
        assert set(prepared[method]) == set(map(str, BUDGETS))
        designs[method] = {}
        for n in BUDGETS:
            row = prepared[method][str(n)]
            assert row['sample_size'] == n and row['regression_rank'] == 6 and row['degrees'] == n-6
            assert row['public_identity'] == model['public_identity']
            assert row['prepared_identity'] == digest({k: v for k, v in row.items() if k != 'prepared_identity'})
            assert row['sampling_keys'] == list(order[:n])
            assert row['geometry_columns'] == ['leverage', 'intercept_covariance', 'slope_leverage', 'conditional_leverage']
            matrix = tuple(tuple(map(F, x)) for x in row['precision_matrix_exact'])
            covariance = tuple(tuple(map(F, x)) for x in row['inverse_precision_exact'])
            full_geometry = tuple(tuple(map(F, x)) for x in row['design_geometry_exact'])
            assert len(matrix) == len(covariance) == 6 and all(len(x) == 6 for x in (*matrix, *covariance))
            assert len(full_geometry) == 3125 and all(len(x) == 4 for x in full_geometry)
            if reconstruct:
                independent = public_design(features, scales, order[:n])
                assert matrix == independent['matrix'] and covariance == independent['inverse']
                assert full_geometry == independent['geometry']
            designs[method][n] = {'keys': order[:n], 'features': features, 'matrix': matrix,
                                  'inverse': covariance, 'geometry': full_geometry,
                                  'prepared_identity': row['prepared_identity']}
    assert set(calibration) == set(map(str, BUDGETS))
    overlap = [len(set(orders[METHODS[0]][:n]) & set(orders[METHODS[1]][:n])) for n in BUDGETS]
    union = [len(set(orders[METHODS[0]][:n]) | set(orders[METHODS[1]][:n])) for n in BUDGETS]
    assert overlap == [0, 17, 293] and union == [120, 463, 1627]
    return {'model': model, 'features': features, 'scales': scales, 'objectives': objectives,
            'orders': {m: tuple(orders[m]) for m in METHODS}, 'designs_by_method': designs,
            'calibration': calibration,
            'union_keys': tuple(sorted(set(orders[METHODS[0]]) | set(orders[METHODS[1]])))}


def risk_data_for_method(data, method, helpers):
    """Adapt new public-only objects to the frozen independent risk helper."""
    designs = data['designs_by_method'][method]
    return {'model': data['model'], 'designs': designs, 'calibration': data['calibration'],
            'objectives': data['objectives'], 'scales': data['scales'],
            '_mp_geometry': {n: tuple(tuple(helpers.m(x) for x in row) for row in designs[n]['geometry']) for n in BUDGETS},
            '_mp_scales': tuple(helpers.m(s) for s in data['scales']), '_hv_cache': {}}


def exact_statistics(raw_values, orders, designs, features, scales, budgets=BUDGETS):
    """Two strictly separated prefix views of one decoded new-response map.

    Integer accumulators preserve every binary64 response exactly. The common
    representation denominator can depend on saved values outside a prefix,
    but cancels exactly: every prefix statistic is a function of that prefix's
    own values only. Future/other-prefix observations enter no sum or fitted
    value. No production sufficient-statistic code is used.
    """
    assert all(type(k) is int and isinstance(value, F) for k, value in raw_values.items())
    denominator = math.lcm(*(value.denominator for value in raw_values.values()))
    weights = tuple(1/s**2 for s in scales)
    weight_denominator = math.lcm(*(weight.denominator for weight in weights))
    integer_weights = tuple(int(weight*weight_denominator) for weight in weights)
    integer_features = tuple(tuple(int(4*x) for x in row) for row in features)
    assert all(F(y, 4) == x for row, irow in zip(features, integer_features) for x, y in zip(row, irow))
    output = {}
    for method, order in orders.items():
        assert len(order) == len(set(order)) and set(order) <= raw_values.keys()
        sums, squares = [0]*6, 0
        for n, key in enumerate(order, 1):
            y = raw_values[key]*denominator
            assert y.denominator == 1
            y = y.numerator
            w = integer_weights[key]
            for j in range(6):
                sums[j] += w*integer_features[key][j]*y
            squares += w*y*y
            if n in budgets:
                rhs = tuple(F(value, 4*weight_denominator*denominator) for value in sums)
                covariance = designs[method][n]['inverse']
                estimates = tuple(sum((covariance[i][j]*rhs[j] for j in range(6)), F(0)) for i in range(6))
                sse = F(squares, weight_denominator*denominator**2) - sum((rhs[j]*estimates[j] for j in range(6)), F(0))
                assert sse >= 0
                output[method, n] = (estimates, sse)
    assert len(output) == len(orders)*len(budgets)
    return output


def contains_exact(interval, value):
    lo, hi = map(F, interval)
    assert lo <= value <= hi, ('Exact binary64 statistic outside enclosure', str(value), interval)


def new_raw_records(path, world, replication, union_keys, features, scales):
    """Decode the new persisted response/noise once; never regenerate a PRNG.

    The caller invokes this only after the rep's six recommendation files have
    been durably saved. True coefficients here check the sampler's arithmetic;
    they are not passed to the exact-statistic or risk-support calculations.
    """
    entropy = [20260909, 1300913, world, replication]
    stream_id = hashlib.sha256(json.dumps(entropy, separators=(',', ':')).encode()).hexdigest()
    coefficients = ((F(-11, 20), F(-2, 5), F(-3, 10))[world],
                    F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50))
    values = {}
    with Path(path).open(encoding='utf-8') as handle:
        for ordinal, line in enumerate(handle, 1):
            assert line.endswith('\n') and line.strip(), 'Raw file contains an incomplete/empty record'
            row = json.loads(line)
            assert ordinal <= len(union_keys)
            key = union_keys[ordinal-1]
            assert row['world_index'] == world and row['replication'] == replication and row['key'] == key
            assert type(row['key']) is int and key not in values
            assert row['scalar_call_index'] == row['cumulative_scalar_calls'] == ordinal
            assert row['new_scalar_calls'] == 1
            assert row['seed_entropy'] == entropy and row['stream_id'] == stream_id
            assert row['bit_generator'] == 'PCG64' and row['normal_source'] == 'numpy_generator_standard_normal'
            assert row['generation_order'] == 'ascending_authorized_union_key'
            z = float.fromhex(row['standard_normal_hex'])
            y = float.fromhex(row['response_hex'])
            assert math.isfinite(z) and math.isfinite(y)
            assert z.hex() == row['standard_normal_hex'] and y.hex() == row['response_hex']
            mean = sum((x*b for x, b in zip(features[key], coefficients)), F(0))
            expected = float(mean)+float(scales[key])*z
            assert expected.hex() == row['response_hex'], ('Saved Gaussian arithmetic differs', world, replication, key)
            values[key] = F.from_float(y)
    assert tuple(values) == tuple(union_keys) and len(values) == 1627
    return values, {'raw_response_values_parsed': len(values),
                    'saved_standard_normal_values_parsed': len(values),
                    'unique_world_replication_key_identities': len(values),
                    'raw_sha256': sha(path), 'stream_id': stream_id}


def statistic_snapshot_check(snapshot, exact_state, n):
    coefficients, sse = exact_state
    assert len(snapshot['coefficient_estimate_intervals']) == 6
    for interval, coefficient in zip(snapshot['coefficient_estimate_intervals'], coefficients):
        contains_exact(interval, coefficient)
    contains_exact(snapshot['sse_interval'], sse)
    if 'variance_estimate_interval' in snapshot:
        contains_exact(snapshot['variance_estimate_interval'], sse/(n-6))
    return {'exact_coefficient_enclosures_checked': 6, 'exact_sse_enclosures_checked': 1,
            'statistic_midpoints_are_not_substituted_for_exact_response_reconstruction': True}


def exact_paired_p(new_only, old_only):
    assert type(new_only) is int and type(old_only) is int and min(new_only, old_only) >= 0
    m = new_only + old_only
    if m == 0:
        return F(1)
    return min(F(1), F(2*sum(math.comb(m, j) for j in range(min(new_only, old_only)+1)), 2**m))


def holm(pvalues):
    """Stable keys resolve display ties; adjusted p is tie-invariant."""
    keys = sorted(pvalues, key=lambda key: (pvalues[key], key))
    running, output = F(0), {}
    for i, key in enumerate(keys):
        running = min(F(1), max(running, (len(keys)-i)*pvalues[key]))
        output[key] = running
    return output


def numerical_counters():
    return {'full_grid_entries_checked': 0, 'point_evaluations_checked': 0,
            'concave_tangents_checked': 0, 'first_point_exact_overrides': 0,
            'independent_portfolios_enumerated': 0, 'empty_parameter_records': 0,
            'max_statistic_interval_width': F(0), 'minimum_grid_boundary_distance': mp.inf,
            'last_branches': Counter(), 'point_branches': Counter(),
            'nonconverged_designs': 0, 'missing_finite_lower_designs': 0,
            'audit_unresolved': []}


def close(actual, expected):
    assert math.isclose(float(actual), float(expected), rel_tol=2e-11, abs_tol=3e-13), (actual, expected)


def moments_check(record, values):
    values = tuple(map(F, values))
    n = len(values)
    mean = sum(values, F(0))/n
    variance = sum(((v-mean)**2 for v in values), F(0))/(n-1) if n > 1 else F(0)
    sd = mp.sqrt(mp.mpf(variance.numerator)/variance.denominator)
    close(record['mean'], mean)
    close(record['sample_standard_deviation'], sd)
    close(record['pointwise_monte_carlo_standard_error'], sd/mp.sqrt(n))
    close(record['minimum'], min(values))
    close(record['maximum'], max(values))


def binomial_check(record, count, helpers):
    assert record['count'] == count and record['replications'] == 64
    close(record['proportion'], F(count, 64))
    lo, hi = record['pointwise_95_clopper_pearson_interval']
    if count == 0:
        assert lo == 0
    else:
        helpers._prior.beta_check(lo, count, 65-count, .025)
    if count == 64:
        assert hi == 1
    else:
        helpers._prior.beta_check(hi, count+1, 64-count, .975)


def summary_check(summary, rows, helpers):
    """All exact outcomes, pairings, costs/statistics and nine primary tests."""
    expected = {(w, r, n, method) for w in range(3) for r in range(64)
                for n in BUDGETS for method in METHODS}
    index = {(r['world_index'], r['replication'], r['budget'], r['method']): r for r in rows}
    assert len(rows) == len(index) == 1152 and set(index) == expected
    for row in rows:
        assert all(type(row[name]) is int for name in ('world_index', 'replication', 'budget'))
        assert all(type(row[name]) is bool for name in ('unsafe', 'empty', 'empty_parameter_intersection', 'numerical_abstention'))
        assert set(row['safe_quality_success']) == set(RHOS)
        assert all(type(value) is bool for value in row['safe_quality_success'].values())
        assert not row['empty'] or not row['unsafe']
        assert type(row['accepted_count']) is int and 0 <= row['accepted_count'] <= 3125
        hv, loss = F(row['feasible_hypervolume_exact']), F(row['feasible_hypervolume_loss_exact'])
        ratio = F(row['relative_hypervolume_exact'])
        assert hv >= 0 and loss >= 0 and hv+loss > 0 and ratio == hv/(hv+loss)
        assert all(row['safe_quality_success'][rho] == (not row['unsafe'] and not row['empty'] and ratio >= F(rho)) for rho in RHOS)
    cells = {(r['world_index'], r['budget'], r['method']): r for r in summary['cells']}
    assert len(cells) == len(summary['cells']) == 18
    for (w, n, method), cell in cells.items():
        chosen = [index[w, rep, n, method] for rep in range(64)]
        assert cell['replications'] == 64
        for name in ('unsafe', 'empty'):
            binomial_check(cell[name], sum(r[name] for r in chosen), helpers)
        unsafe = sum(r['unsafe'] for r in chosen)
        if unsafe == 64:
            assert cell['unsafe']['pointwise_one_sided_95_upper'] == 1
        else:
            helpers._prior.beta_check(cell['unsafe']['pointwise_one_sided_95_upper'], unsafe+1, 64-unsafe, .95)
        assert set(cell['success']) == set(RHOS)
        for rho in RHOS:
            binomial_check(cell['success'][rho], sum(r['safe_quality_success'][rho] for r in chosen), helpers)
        assert cell['safe_nonempty_count'] == sum(not r['unsafe'] and not r['empty'] for r in chosen)
        for name in ('empty_parameter_intersection', 'numerical_abstention'):
            assert cell[name+'_count'] == sum(r[name] for r in chosen)
        assert cell['ambiguous_numeric_designs_abstained'] == sum(r['ambiguous_numeric_designs_abstained'] for r in chosen)
        for name in ('feasible_hypervolume', 'relative_hypervolume', 'feasible_hypervolume_loss'):
            values = tuple(F(r[name+'_exact']) for r in chosen)
            exact_mean = sum(values, F(0))/64
            assert F(cell['mean_'+name+'_exact']) == exact_mean
            close(cell['mean_'+name], exact_mean)
            moments_check(cell[name+'_statistics'], values)
        close(cell['mean_accepted_count'], F(sum(r['accepted_count'] for r in chosen), 64))
        close(cell['mean_inference_seconds'], sum(r['inference_seconds'] for r in chosen)/64)
        for name in ('nonconverged_design_count', 'missing_finite_lower_count',
                     'reliable_point_evaluations', 'complete_risk_grid_design_count'):
            if all(name in r for r in chosen):
                assert cell[name+'_total'] == sum(r[name] for r in chosen)
    pairs = {(r['world_index'], r['budget'], r['rho']): r for r in summary['paired_method_comparisons']}
    assert len(pairs) == len(summary['paired_method_comparisons']) == 36
    expected_p = {}
    for (w, n, rho), item in pairs.items():
        assert item['replications'] == 64
        old = [index[w, rep, n, METHODS[0]] for rep in range(64)]
        new = [index[w, rep, n, METHODS[1]] for rep in range(64)]
        outcomes = Counter((a['safe_quality_success'][rho], b['safe_quality_success'][rho]) for a, b in zip(old, new))
        for name, state in [('greedy_only_success', (False, True)), ('existing_only_success', (True, False)),
                            ('both_success', (True, True)), ('both_failure', (False, False))]:
            assert item[name] == outcomes[state]
        delta = F(outcomes[False, True]-outcomes[True, False], 64)
        assert F(item['paired_difference_exact']) == delta
        close(item['paired_difference'], delta)
        for name in ('feasible_hypervolume', 'relative_hypervolume'):
            differences = [F(b[name+'_exact'])-F(a[name+'_exact']) for a, b in zip(old, new)]
            assert F(item['paired_'+name+'_difference_exact']) == sum(differences, F(0))/64
            moments_check(item['paired_'+name+'_difference_statistics'], differences)
        assert item['comparison_role'] == ('primary' if rho == '9/10' else 'prespecified_secondary_no_new_hypothesis_test')
        if rho == '9/10':
            expected_p[w, n] = exact_paired_p(outcomes[False, True], outcomes[True, False])
    budget_pairs = {(r['world_index'], r['method'], r['low_budget'], r['high_budget'], r['rho']): r
                    for r in summary['paired_budget_comparisons']}
    assert len(budget_pairs) == len(summary['paired_budget_comparisons']) == 48
    assert set(budget_pairs) == {(w, method, a, b, rho) for w in range(3) for method in METHODS
                                 for a, b in zip(BUDGETS[:-1], BUDGETS[1:]) for rho in RHOS}
    for (w, method, low, high, rho), item in budget_pairs.items():
        old = [index[w, rep, low, method] for rep in range(64)]
        new = [index[w, rep, high, method] for rep in range(64)]
        changes = [int(b['safe_quality_success'][rho])-int(a['safe_quality_success'][rho]) for a, b in zip(old, new)]
        assert item['improved'] == changes.count(1) and item['worsened'] == changes.count(-1) and item['same'] == changes.count(0)
        assert F(item['paired_difference_exact']) == F(sum(changes), 64)
        close(item['paired_difference'], F(sum(changes), 64))
        for name in ('feasible_hypervolume', 'relative_hypervolume'):
            differences = [F(b[name+'_exact'])-F(a[name+'_exact']) for a, b in zip(old, new)]
            assert F(item['paired_'+name+'_difference_exact']) == sum(differences, F(0))/64
            if name == 'relative_hypervolume':
                moments_check(item['paired_'+name+'_difference_statistics'], differences)
    tests = {(r['world_index'], r['budget']): r for r in summary['primary_rho_09_tests']}
    assert len(tests) == len(summary['primary_rho_09_tests']) == 9 and set(tests) == set(expected_p)
    adjusted = holm(expected_p)
    sorted_keys = sorted(expected_p, key=lambda key: (expected_p[key], key))
    for key, item in tests.items():
        pair = pairs[*key, '9/10']
        a, b = pair['greedy_only_success'], pair['existing_only_success']
        assert item['rho'] == '9/10' and item['greedy_only_success'] == a and item['existing_only_success'] == b
        assert item['discordant_pairs'] == a+b and F(item['p_two_sided_exact']) == expected_p[key]
        close(item['p_two_sided'], expected_p[key])
        assert F(item['holm_adjusted_p_exact']) == adjusted[key]
        close(item['holm_adjusted_p'], adjusted[key])
        assert item['holm_sorted_rank'] == sorted_keys.index(key)+1
        reject = adjusted[key] <= F(1, 20)
        direction = 'greedy_higher' if a > b else 'existing_higher' if a < b else 'equal_success_proportions'
        assert item['direction'] == direction and item['reject_familywise_05'] == reject
        assert item['greedy_improvement_significant'] == (reject and a > b)
        assert item['greedy_deterioration_significant'] == (reject and a < b)
    family = summary['primary_family']
    assert family['rho'] == '9/10' and family['comparisons'] == 9 and family['alternative'] == 'two_sided'
    assert family['multiplicity'] == 'Holm' and F(family['familywise_error_exact']) == F(1, 20)
    assert family['secondary_rhos'] == ['1/2', '4/5', '1'] and F(family['zero_discordance_p_exact']) == 1
    return {'single_method_cells_checked': 18, 'method_pairs_checked': 36,
            'nested_budget_pairs_checked': 48, 'primary_tests_checked': 9,
            'primary_pvalues_exact': {str(k): str(v) for k, v in expected_p.items()},
            'holm_adjusted_exact': {str(k): str(v) for k, v in adjusted.items()}}


def fixtures():
    """Deterministic arithmetic correctness checks, not performance data."""
    features, scales, _ = public_formula()
    keys = (0, 4, 20, 100, 500, 2500, 1, 2)
    orders = {'forward': keys, 'reordered': (4, 0, 20, 100, 500, 2500, 2, 1)}
    budgets = (7, 8)
    designs = {method: {n: public_design(features, scales, order[:n]) for n in budgets}
               for method, order in orders.items()}
    values = {key: F.from_float(float((i*i-3*i+2)/16)) for i, key in enumerate(keys)}
    result = exact_statistics(values, orders, designs, features, scales, budgets)
    for method, order in orders.items():
        for n in budgets:
            rhs = tuple(sum((features[k][j]*values[k]/scales[k]**2 for k in order[:n]), F(0)) for j in range(6))
            covariance = designs[method][n]['inverse']
            estimates = tuple(sum((covariance[i][j]*rhs[j] for j in range(6)), F(0)) for i in range(6))
            residual = sum(((values[k]-sum((features[k][j]*estimates[j] for j in range(6)), F(0)))**2/scales[k]**2
                            for k in order[:n]), F(0))
            assert result[method, n] == (estimates, residual)
    assert result['forward', 8] == result['reordered', 8]
    changed = dict(values)
    # Key 2 is future to forward/N7 and already present in reordered/N7.
    # It also forces a much larger common representation denominator.
    changed[2] = F.from_float(float.fromhex('0x1.0p-500'))
    isolated = exact_statistics(changed, orders, designs, features, scales, budgets)
    assert isolated['forward', 7] == result['forward', 7]
    assert isolated['reordered', 7] != result['reordered', 7]
    assert exact_paired_p(0, 0) == 1 and exact_paired_p(6, 0) == F(1, 32)
    assert exact_paired_p(3, 3) == 1 and exact_paired_p(2, 7) == F(23, 128)
    adjusted = holm({(0,): F(1, 100), (1,): F(1, 100), (2,): F(1, 5)})
    assert adjusted == {(0,): F(3, 100), (1,): F(3, 100), (2,): F(1, 5)}
    return {'status': 'passed', 'checked_at_utc': timestamp(),
            'audit_source_sha256': sha(__file__), 'exact_statistics_fixtures': 4,
            'future_and_other_prefix_denominator_isolation_fixtures': 1,
            'raw_performance_records_read': 0, 'old_response_values_parsed': 0,
            'sampler_calls': 0, 'rng_calls': 0,
            'scope': 'Deterministic arithmetic fixtures only; no performance study.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('fixtures',), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = fixtures()
    save(args.output, result)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
