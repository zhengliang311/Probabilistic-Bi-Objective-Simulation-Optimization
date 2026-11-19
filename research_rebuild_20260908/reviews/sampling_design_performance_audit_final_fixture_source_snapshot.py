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
import tempfile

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


def bound_path(directory, relative):
    directory = Path(directory).resolve()
    path = (directory/relative).resolve()
    assert path.is_relative_to(directory), ('Path escaped source', relative)
    return path


def bound_hashes(directory, hashes):
    for relative, expected in hashes.items():
        assert sha(bound_path(directory, relative)) == expected, ('Source changed', relative)


def authenticate(source):
    source = Path(source).resolve()
    ready = read(source/'ready.json')
    assert ready['status'] == 'prepared'
    assert set(ready['input_hashes']) == {'public_model.json', 'orders.json', 'prepared_designs.json',
                                        'calibration.json', 'evaluation_inputs/geometry.json', 'protocol.json'}
    bound_hashes(source, ready['input_hashes'])
    bound_hashes(ROOT, ready['predecessor_hashes'])
    bound_hashes(ROOT, ready['new_source_hashes'])
    bound_hashes(source/'source_snapshot', ready['new_source_hashes'])
    for name in (*PURE_DEPENDENCIES, 'reviews/audit_sampling_design_performance.py'):
        assert name in ready['new_source_hashes']
    assert ready['new_source_hashes']['reviews/audit_sampling_design_performance.py'] == sha(__file__)
    for name in ('new_scalar_calls', 'old_response_values_parsed', 'old_statistics_imported', 'old_recommendations_imported'):
        assert ready[name] == 0
    return ready


def load_public(source, *, reconstruct):
    return public_bundle_check(read(source/'public_model.json'), read(source/'orders.json'),
                               read(source/'prepared_designs.json'), read(source/'calibration.json'),
                               reconstruct=reconstruct)


def prepared_audit(source):
    tick = time.monotonic()
    ready = authenticate(source)
    assert not (source/'worlds').exists(), 'Preparation audit must precede every new-world execution'
    protocol = read(source/'protocol.json')
    for name, expected in {'world_count': 3, 'replications_per_world': 64,
            'maximum_union_size': 1627, 'new_scalar_responses': 312384,
            'unique_method_key_reads': 368640, 'view_response_reads': 483840,
            'repeated_budget_view_reads': 115200, 'new_statistics_updates': 368640,
            'new_recommendations': 1152, 'compute_processes': 3,
            'per_world_body_seconds_limit': 14400, 'primary_tests': 9,
            'max_evaluations_per_design': 12, 'new_independent_confirmation_samples': 0}.items():
        assert protocol[name] == expected, name
    assert protocol['methods'] == list(METHODS) and protocol['budgets'] == list(BUDGETS)
    assert protocol['new_stream_namespace'] == [20260909, 1300913]
    assert protocol['overlap_by_budget'] == [0, 17, 293] and protocol['bit_generator'] == 'PCG64'
    assert protocol['primary_rho'] == '9/10' and protocol['secondary_rhos'] == ['1/2', '4/5', '1']
    assert protocol['test'] == 'two-sided exact conditional McNemar' and protocol['multiplicity'] == 'Holm'
    assert F(protocol['family_error_exact']) == F(1, 20)
    assert F(protocol['optimization_tolerance_exact']) == F(1, 10**8) and F(protocol['risk_quantum_exact']) == F(1, 10**12)
    data = load_public(source, reconstruct=True)
    previous = ROOT/'outputs/sampling_design_information'
    original_inputs = read(previous/'public_inputs.json')
    selected = read(previous/'selected_order.json')
    sampling_identity = digest({'features': data['model']['features'], 'scales': data['model']['scales'],
                                'feature_integer_unit': 4, 'scale_integer_unit': 400})
    assert original_inputs['public_identity'] == selected['public_identity'] == sampling_identity
    assert original_inputs['features'] == data['model']['features'] and original_inputs['scales'] == data['model']['scales']
    assert original_inputs['old_order_prefix960'] == list(data['orders'][METHODS[0]])
    assert selected['sampling_keys'] == list(data['orders'][METHODS[1]])
    old_audit_name = 'reviews/sampling_design_output_independent_audit.json'
    assert ready['predecessor_hashes'][old_audit_name] == 'f66f6393cd4bdc4a7575965fd646aea20dd278e0374c56433808d7d8d632a952'
    old_audit = read(ROOT/old_audit_name)
    assert old_audit['status'] == 'passed' and old_audit['candidate_scores_independently_recomputed'] == 2520945
    prior_rows = {}
    for method in METHODS:
        for n in BUDGETS:
            name = f'rows/{method}_n{n}.json'
            assert sha(previous/name) == old_audit['row_hashes'][name]
            row = read(previous/name)
            assert row['public_identity'] == sampling_identity
            design = data['designs_by_method'][method][n]
            assert row['sampling_keys'] == list(design['keys'])
            assert tuple(tuple(map(F, r)) for r in row['precision_matrix_exact']) == design['matrix']
            assert tuple(tuple(map(F, r)) for r in row['covariance_factor_exact']) == design['inverse']
            assert tuple(map(F, row['h_exact'])) == tuple(r[0] for r in design['geometry'])
            prior_rows[name] = sha(previous/name)
    helpers = independent_lr_helpers()
    cdf_checks = sum(helpers.calibration_check(data['calibration'][str(n)], n) for n in BUDGETS)
    assert sha(source/'calibration.json') == ready['predecessor_hashes']['outputs/regression_joint_likelihood_serial/calibration.json']
    assert sha(source/'evaluation_inputs/geometry.json') == ready['predecessor_hashes']['outputs/regression_joint_likelihood_serial/evaluation_inputs/geometry.json']
    truth = read(source/'evaluation_inputs/geometry.json')
    assert len(truth['worlds']) == 3
    true_portfolios = 0
    for w, expected in enumerate((F(5367, 10000), F(16749, 40000), F(11041, 32000))):
        row = truth['worlds'][w]
        assert row['uncertain_keys'] == [] and row['feasible_keys'] == row['possibly_feasible_keys']
        value, keys, frontier, enumerated = helpers.optimum(data['objectives'], row['feasible_keys'])
        assert F(row['optimum_lower_exact']) == F(row['optimum_upper_exact']) == value == expected
        true_portfolios += enumerated
    return {'status': 'passed', 'checked_at_utc': timestamp(), 'audit_mode': 'prepared',
        'source_directory': str(source.relative_to(ROOT)).replace('\\', '/'),
        'prepared_ready_sha256': sha(source/'ready.json'), 'prepared_input_hashes': ready['input_hashes'],
        'source_hashes': ready['new_source_hashes'], 'predecessor_hashes': ready['predecessor_hashes'],
        'audit_source_sha256': sha(__file__), 'independent_helper_source_hashes': PURE_DEPENDENCIES,
        'public_designs_exactly_rebuilt': 6, 'full_domain_directions_exactly_rebuilt': 18750,
        'direction_components_exactly_rebuilt': 75000, 'prior_public_row_hashes': prior_rows,
        'calibration_records_checked': 3, 'independent_90_digit_calibration_cdf_evaluations': cdf_checks,
        'truth_portfolios_independently_enumerated': true_portfolios,
        'old_response_values_parsed': 0, 'old_statistics_imported': 0, 'raw_response_values_parsed': 0,
        'sampler_calls': 0, 'rng_calls': 0, 'elapsed_seconds': time.monotonic()-tick,
        'exact_scope': 'Public six Gram/inverse matrices, all direction geometry, source links, prior H0 portfolios.',
        'high_precision_scope': '90-digit independent convolution and root checks of unchanged three calibration records; not a second outward-arithmetic proof.'}


def check_pre_audit(source, pre_audit):
    report = read(pre_audit)
    assert report['status'] == 'passed' and report['audit_mode'] == 'prepared'
    assert report['prepared_ready_sha256'] == sha(source/'ready.json')
    assert report['prepared_input_hashes'] == read(source/'ready.json')['input_hashes']
    assert report['audit_source_sha256'] == sha(__file__)
    return report


def complete_event_blocks(path):
    """An incomplete final event is not read as a persisted finished event."""
    if not path.exists():
        return []
    raw = path.read_bytes()
    lines = raw.splitlines(keepends=True)
    events = [json.loads(line) for line in lines if line.endswith(b'\n')]
    complete = []
    block = []
    for row in events:
        block.append(row)
        if row.get('event') == 'replication_completed':
            complete.append(block)
            block = []
    return complete


def check_event_block(block, world, replication):
    expected = ['raw_reserved', 'raw_saved']
    for method in METHODS:
        for n in BUDGETS:
            expected.extend(['statistics_saved', 'recommendation_saved'])
    expected.extend(['all_six_recommendations_saved', 'evaluation_saved', 'replication_completed'])
    assert [x['event'] for x in block] == expected
    assert all(type(x['world_index']) is int and type(x['replication']) is int
               and x['world_index'] == world and x['replication'] == replication for x in block)
    for i, (method, n) in enumerate((m, n) for m in METHODS for n in BUDGETS):
        for row in block[2+2*i:4+2*i]:
            assert row['method'] == method and row['budget'] == n
    assert block[-3]['recommendations'] == [{k: v for k, v in block[3+2*i].items() if k != 'event'} for i in range(6)]


def check_cache_counts(counts, *, finished=False):
    exact = {'scalar_calls_attempted': 1627, 'scalar_draws_completed': 1627,
        'authorized_union_key_count': 1627, 'prefix_views_created': 6,
        'view_response_reads': 2520, 'unique_method_key_reads': 1920,
        'repeated_budget_view_reads': 600, 'distinct_cached_keys_returned': 1627,
        'failed': False, 'failed_key': None, 'new_scalar_responses': 1627}
    for name, value in exact.items():
        assert counts[name] == value, (name, counts[name], value)
    if finished:
        assert counts['new_statistics_updates'] == 1920 and counts['new_recommendations'] == 6
        assert math.isfinite(counts['evaluation_seconds']) and counts['evaluation_seconds'] >= 0


def verify_replication(source, world, replication, block, data, risk_data, helpers):
    tick = time.monotonic()
    shard = source/'worlds'/f'world{world}'
    check_event_block(block, world, replication)
    artifacts = {}
    def artifact(path, expected):
        resolved = bound_path(shard, path)
        assert sha(resolved) == expected
        artifacts[path] = expected
        return resolved
    reservation = read(artifact(block[0]['path'], block[0]['sha256']))
    assert reservation['world_index'] == world and reservation['replication'] == replication
    assert reservation['union_keys'] == list(data['union_keys'])
    assert reservation['reserved_count'] == block[0]['reserved_count'] == 1627
    assert reservation['actual_draws_at_reservation'] == 0
    entropy = [20260909, 1300913, world, replication]
    stream_id = hashlib.sha256(json.dumps(entropy, separators=(',', ':')).encode()).hexdigest()
    assert reservation['seed_entropy'] == entropy and reservation['stream_id'] == stream_id
    assert block[1]['count'] == 1627
    # Authenticate every persisted recommendation before reading the raw data.
    for item in block[-3]['recommendations']:
        artifact(item['recommendation_path'], item['recommendation_sha256'])
        artifact(item['statistics_path'], item['statistics_sha256'])
    raw_path = artifact(block[1]['path'], block[1]['sha256'])
    values, raw_check = new_raw_records(raw_path, world, replication, data['union_keys'], data['features'], data['scales'])
    exact_states = exact_statistics(values, data['orders'], data['designs_by_method'], data['features'], data['scales'])
    numeric = numerical_counters()
    numerical_abstentions = 0
    expected_rows = []
    numerical_records = []
    for i, (method, n) in enumerate((m, n) for m in METHODS for n in BUDGETS):
        se, re = block[2+2*i], block[3+2*i]
        snapshot = read(artifact(se['path'], se['sha256']))
        rec = read(artifact(re['recommendation_path'], re['recommendation_sha256']))
        design = data['designs_by_method'][method][n]
        for record in (snapshot, rec):
            assert record['world_index'] == world and record['replication'] == replication
            assert record['method'] == method and record['budget'] == n
            assert record['public_identity'] == data['model']['public_identity']
            assert record['prepared_identity'] == design['prepared_identity']
            assert record['raw_path'] == block[1]['path'] and record['raw_sha256'] == block[1]['sha256']
        assert rec['statistics_path'] == re['statistics_path'] == se['path']
        assert rec['statistics_sha256'] == re['statistics_sha256'] == se['sha256']
        assert rec['inference_seconds'] == re['inference_seconds'] and rec['inference_seconds'] >= 0
        previous = {60: 0, 240: 60, 960: 240}[n]
        assert snapshot['new_statistics_updates'] == se['new_statistics_updates'] == n-previous
        assert snapshot['cumulative_statistics_updates'] == n
        statistic_snapshot_check(snapshot, exact_states[method, n], n)
        statistic_snapshot_check(rec, exact_states[method, n], n)
        natural = tuple(map(F, snapshot['sse_natural_interval']))
        assert natural[0] <= exact_states[method, n][1] <= natural[1]
        assert tuple(map(F, snapshot['sse_interval'])) == (max(F(0), natural[0]), natural[1])
        assert snapshot['sse_nonnegative_intersection_applied'] == (natural[0] < 0)
        for field in ('coefficient_estimate_intervals', 'sse_interval'):
            assert snapshot[field] == rec[field]
        before = numeric['full_grid_entries_checked']
        if rec['numerical_abstention']:
            assert F(rec['sse_interval'][0]) == 0 and not rec['empty_parameter_intersection']
            assert rec['upper_risk_grid'] == rec['accepted_keys'] == rec['recommended_keys'] == []
            assert rec['status'] == 'sse_interval_not_strictly_positive' and F(rec['hypervolume_exact']) == 0
            numerical_abstentions += 1
        else:
            try:
                helpers.risk_record(rec, snapshot, n, risk_data[method], numeric)
            except AssertionError as exc:
                numeric['audit_unresolved'].append({'world_index': world, 'replication': replication,
                    'method': method, 'budget': n, 'reason': 'Independent midpoint numerical trace check needs review; '
                    'a legitimate conservative interval branch is not automatically a production error.',
                    'assertion': str(exc)})
            if rec['empty_parameter_intersection']:
                assert F(rec['hypervolume_exact']) == 0
        numerical_records.append({'method': method, 'budget': n,
            'saved_grid_entries': len(rec['upper_risk_grid']),
            'independently_checked_grid_entries': numeric['full_grid_entries_checked']-before,
            'nonconverged_design_count': rec['nonconverged_design_count'],
            'missing_finite_lower_count': rec['missing_finite_lower_count']})
        if 'truth' not in data:
            data['truth'] = read(source/'evaluation_inputs/geometry.json')
        evaluation = helpers.expected_evaluation(rec, world, data)
        expected_rows.append({k: v for k, v in re.items() if k != 'event'} | evaluation | {
            'nonconverged_design_count': rec['nonconverged_design_count'],
            'missing_finite_lower_count': rec['missing_finite_lower_count'],
            'reliable_point_evaluations': sum(rec['evaluations_per_design']),
            'complete_risk_grid_design_count': len(rec['upper_risk_grid'])})
    evaluation = read(artifact(block[-2]['path'], block[-2]['sha256']))
    assert block[-2]['rows'] == 6 and evaluation == expected_rows
    check_cache_counts(block[-3]['cache_counts'])
    assert block[-3]['new_statistics_updates'] == 1920
    check_cache_counts(block[-1]['counts'], finished=True)
    assert block[-1]['counts']['evaluation_seconds'] == block[-2]['evaluation_seconds']
    return {'status': 'passed' if not numeric['audit_unresolved'] else 'audit_unresolved',
        'world_index': world, 'replication': replication, 'checked_at_utc': timestamp(),
        'prepared_ready_sha256': sha(source/'ready.json'), 'audit_source_sha256': sha(__file__),
        'event_block_sha256': digest(block), 'artifact_hashes': artifacts,
        'raw_check': raw_check, 'exact_coefficient_intervals_checked': 36,
        'exact_sse_intervals_checked': 6, 'recommendations_checked': 6,
        'numerical_abstention_records': numerical_abstentions,
        'numerical_checks': numeric, 'per_recommendation_numeric_scope': numerical_records,
        'evaluation_rows': evaluation, 'pair_counts': block[-1]['counts'],
        'elapsed_seconds': time.monotonic()-tick}


def stream_audit(source, pre_audit, world, cache_directory, output, poll_seconds=10):
    assert type(world) is int and world in range(3)
    authenticate(source)
    check_pre_audit(source, pre_audit)
    data = load_public(source, reconstruct=False)
    helpers = independent_lr_helpers()
    risk_data = {method: risk_data_for_method(data, method, helpers) for method in METHODS}
    cache_directory.mkdir(parents=True, exist_ok=True)
    shard = source/'worlds'/f'world{world}'
    cache_hashes = {}
    tick = time.monotonic()
    for replication in range(64):
        while True:
            if (shard/'failure.json').exists():
                raise RuntimeError('Producer shard failed; preserve audit prefix without complete-case substitution')
            blocks = complete_event_blocks(shard/'events.jsonl')
            if len(blocks) > replication:
                break
            time.sleep(poll_seconds)
        block = blocks[replication]
        path = cache_directory/f'rep{replication:02d}.json'
        if path.exists():
            cached = read(path)
            assert cached['audit_source_sha256'] == sha(__file__)
            assert cached['prepared_ready_sha256'] == sha(source/'ready.json')
            assert cached['event_block_sha256'] == digest(block)
            assert cached['world_index'] == world and cached['replication'] == replication
            bound_hashes(shard, cached['artifact_hashes'])
        else:
            cached = verify_replication(source, world, replication, block, data, risk_data, helpers)
            save(path, cached)
        cache_hashes[path.relative_to(ROOT).as_posix()] = sha(path)
        print(json.dumps({'world_index': world, 'replications_independently_checked': replication+1,
                          'status': cached['status'], 'elapsed_seconds': time.monotonic()-tick}), flush=True)
    while not (shard/'complete.json').exists():
        if (shard/'failure.json').exists():
            raise RuntimeError('Producer failed after the completed prefix')
        time.sleep(poll_seconds)
    completion = read(shard/'complete.json')
    for stem in ('results', 'summary', 'events'):
        assert sha(shard/(stem+('.jsonl' if stem == 'events' else '.json'))) == completion[stem+'_sha256']
    records = [read(ROOT/path) for path in cache_hashes]
    result = {'status': 'passed' if all(r['status'] == 'passed' for r in records) else 'audit_unresolved',
        'audit_mode': 'stream-world', 'world_index': world, 'checked_at_utc': timestamp(),
        'prepared_ready_sha256': sha(source/'ready.json'), 'audit_source_sha256': sha(__file__),
        'pre_execution_audit_sha256': sha(pre_audit), 'cache_hashes': cache_hashes,
        'world_completion_sha256': sha(shard/'complete.json'), 'recommendations_checked': 384,
        'raw_response_values_parsed': sum(r['raw_check']['raw_response_values_parsed'] for r in records),
        'full_risk_grid_entries_checked': sum(r['numerical_checks']['full_grid_entries_checked'] for r in records),
        'audit_unresolved_count': sum(len(r['numerical_checks']['audit_unresolved']) for r in records),
        'sampler_calls': 0, 'rng_calls': 0, 'old_response_values_parsed': 0,
        'elapsed_seconds_including_producer_wait': time.monotonic()-tick}
    save(output, result)
    return result


def full_audit(source, pre_audit, world_reports):
    tick = time.monotonic()
    ready = authenticate(source)
    check_pre_audit(source, pre_audit)
    completion = read(source/'complete.json')
    assert completion['status'] == 'completed' and completion['ready_sha256'] == sha(source/'ready.json')
    assert completion['results_sha256'] == sha(source/'results.json') and completion['summary_sha256'] == sha(source/'summary.json')
    bound_hashes(source, completion['world_artifact_hashes'])
    reports = {read(p)['world_index']: (p, read(p)) for p in world_reports}
    assert len(world_reports) == len(reports) == 3 and set(reports) == set(range(3))
    all_rows, all_records, shard_hashes, cache_hashes = [], [], {}, {}
    for world in range(3):
        report_path, report = reports[world]
        assert report['status'] == 'passed' and report['audit_mode'] == 'stream-world'
        assert report['audit_source_sha256'] == sha(__file__) and report['prepared_ready_sha256'] == sha(source/'ready.json')
        assert report['pre_execution_audit_sha256'] == sha(pre_audit)
        shard = source/'worlds'/f'world{world}'
        assert not (shard/'failure.json').exists() and sha(shard/'complete.json') == report['world_completion_sha256']
        started = read(shard/'started.json')
        assert started['world_index'] == world and started['ready_sha256'] == sha(source/'ready.json')
        assert started['pre_audit_sha256'] == sha(pre_audit) and started['audit_source_sha256'] == sha(__file__)
        blocks = complete_event_blocks(shard/'events.jsonl')
        assert len(blocks) == 64 and sum(map(len, blocks)) == 1088
        assert len((shard/'events.jsonl').read_bytes().splitlines()) == 1088
        assert len(report['cache_hashes']) == 64
        indexed = {}
        for path, expected in report['cache_hashes'].items():
            assert sha(bound_path(ROOT, path)) == expected
            row = read(ROOT/path)
            assert row['world_index'] == world and row['replication'] not in indexed
            indexed[row['replication']] = row
            cache_hashes[path] = expected
        assert set(indexed) == set(range(64))
        current_rows, pair_counts = [], []
        for rep in range(64):
            cached = indexed[rep]
            check_event_block(blocks[rep], world, rep)
            assert cached['status'] == 'passed' and cached['event_block_sha256'] == digest(blocks[rep])
            assert cached['audit_source_sha256'] == sha(__file__) and cached['prepared_ready_sha256'] == sha(source/'ready.json')
            bound_hashes(shard, cached['artifact_hashes'])
            assert cached['numerical_checks']['audit_unresolved'] == []
            current_rows.extend(cached['evaluation_rows'])
            pair_counts.append({'world_index': world, 'replication': rep} | cached['pair_counts'])
            all_records.append(cached)
        assert read(shard/'results.json') == current_rows
        summary = read(shard/'summary.json')
        assert summary['status'] == 'completed' and summary['world_index'] == world
        assert summary['replications_completed'] == 64 and summary['new_recommendations'] == 384
        assert summary['new_scalar_responses'] == 104128 and summary['pair_counts'] == pair_counts
        assert summary['ready_sha256'] == sha(source/'ready.json') and summary['pre_audit_sha256'] == sha(pre_audit)
        close(summary['inference_seconds_sum'], sum(r['inference_seconds'] for r in current_rows))
        all_rows.extend(row | {'world_directory': f'worlds/world{world}'} for row in current_rows)
        for name in ('started.json', 'events.jsonl', 'results.json', 'summary.json', 'complete.json'):
            shard_hashes[f'worlds/world{world}/{name}'] = sha(shard/name)
    rows, summary = read(source/'results.json'), read(source/'summary.json')
    assert rows == all_rows
    totals = {'new_scalar_responses': 312384, 'new_statistics_updates': 368640,
              'view_response_reads': 483840, 'unique_method_key_reads': 368640,
              'repeated_budget_view_reads': 115200, 'new_recommendations': 1152,
              'new_independent_confirmation_samples': 0}
    assert summary['status'] == 'completed'
    for name, expected in totals.items():
        assert summary[name] == expected
    numeric_keys = ('full_grid_entries_checked', 'point_evaluations_checked', 'concave_tangents_checked',
                    'independent_portfolios_enumerated', 'first_point_exact_overrides', 'empty_parameter_records',
                    'nonconverged_designs', 'missing_finite_lower_designs')
    numeric_totals = {name: sum(r['numerical_checks'][name] for r in all_records) for name in numeric_keys}
    saved_grids = sum(x['saved_grid_entries'] for r in all_records for x in r['per_recommendation_numeric_scope'])
    assert numeric_totals['full_grid_entries_checked'] == saved_grids
    assert sum(r['raw_check']['raw_response_values_parsed'] for r in all_records) == 312384
    assert len({r['raw_check']['stream_id'] for r in all_records}) == 192
    stats = summary_check(summary, rows, independent_lr_helpers())
    worlds = [read(source/'worlds'/f'world{w}'/'summary.json') for w in range(3)]
    assert summary['world_body_seconds'] == [w['body_seconds'] for w in worlds]
    close(summary['observed_execution_span_seconds'], (max(w['finished_timestamp_ns'] for w in worlds)-min(w['started_timestamp_ns'] for w in worlds))/1e9)
    close(summary['inference_seconds_sum'], sum(w['inference_seconds_sum'] for w in worlds))
    return {'status': 'passed', 'audit_mode': 'full', 'checked_at_utc': timestamp(),
        'source_directory': source.relative_to(ROOT).as_posix(),
        'prepared_ready_sha256': sha(source/'ready.json'), 'prepared_input_hashes': ready['input_hashes'],
        'results_sha256': sha(source/'results.json'), 'summary_sha256': sha(source/'summary.json'),
        'completion_sha256': sha(source/'complete.json'), 'shard_artifact_hashes': shard_hashes,
        'world_audit_hashes': {str(p.relative_to(ROOT)): sha(p) for p, _ in reports.values()},
        'replication_audit_hashes': cache_hashes, 'audit_source_sha256': sha(__file__),
        'independent_helper_source_hashes': PURE_DEPENDENCIES,
        'raw_response_values_parsed': 312384, 'saved_standard_normal_values_parsed': 312384,
        'unique_world_replication_key_identities': 312384, 'independent_noise_identities_checked': 192,
        'exact_coefficient_intervals_checked': 6912, 'exact_sse_intervals_checked': 1152,
        'recommendations_checked': 1152, 'full_risk_grid_entries_checked': saved_grids,
        'risk_grid_maximum_if_no_whole_record_abstention': 3600000,
        'numerical_abstention_records': sum(r['numerical_abstention_records'] for r in all_records),
        'numerical_totals': numeric_totals, 'statistical_summary_checks': stats,
        'audit_unresolved_count': 0, 'sampler_calls': 0, 'rng_calls': 0,
        'old_response_values_parsed': 0, 'old_statistics_imported': 0,
        'full_phase_raw_numeric_reparses': 0, 'new_performance_optimizers_called': 0,
        'exact_scope': 'Every new binary64 response, six-coefficient WLS/SSE, accepted portfolios/HV, events, keys, hashes, exact paired tests and Holm; stream cache hashes reauthenticated in full.',
        'high_precision_scope': '90-digit midpoint-member verification of every saved LR support point, derivative and complete affine-envelope intersection maximum, plus quantization. Not 3.6 million independent optimizations and not a second outward proof over statistic intervals.',
        'randomness_scope': 'Saved z and response arithmetic checked without regenerating the PRNG. Distinct recorded stream identities do not prove ideal Gaussian independence.',
        'elapsed_seconds_full_binding_phase': time.monotonic()-tick}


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
    identity = {'world_index': 0, 'replication': 0}
    block = [identity | {'event': 'raw_reserved'}, identity | {'event': 'raw_saved'}]
    recommendations = []
    for method in METHODS:
        for n in BUDGETS:
            item = identity | {'method': method, 'budget': n}
            block.extend([item | {'event': 'statistics_saved'}, item | {'event': 'recommendation_saved'}])
            recommendations.append(item)
    block.extend([identity | {'event': 'all_six_recommendations_saved', 'recommendations': recommendations},
                  identity | {'event': 'evaluation_saved'}, identity | {'event': 'replication_completed'}])
    check_event_block(block, 0, 0)
    bad = list(block)
    bad[-3], bad[-2] = bad[-2], bad[-3]
    try:
        check_event_block(bad, 0, 0)
    except AssertionError:
        pass
    else:
        raise AssertionError('An evaluation preceding the six-decision marker escaped the audit')
    with tempfile.TemporaryDirectory(prefix='audit_performance_events_') as directory:
        path = Path(directory)/'synthetic_events.jsonl'
        path.write_text(''.join(json.dumps(x)+'\n' for x in block)+'{"incomplete":', encoding='utf-8')
        assert complete_event_blocks(path) == [block]
    counts = {'scalar_calls_attempted': 1627, 'scalar_draws_completed': 1627,
        'authorized_union_key_count': 1627, 'prefix_views_created': 6, 'view_response_reads': 2520,
        'unique_method_key_reads': 1920, 'repeated_budget_view_reads': 600,
        'distinct_cached_keys_returned': 1627, 'failed': False, 'failed_key': None,
        'new_scalar_responses': 1627, 'new_statistics_updates': 1920,
        'new_recommendations': 6, 'evaluation_seconds': 0.0}
    check_cache_counts(counts, finished=True)
    independent_lr_helpers()  # Source-authenticated pure imports; no data entry point.
    return {'status': 'passed', 'checked_at_utc': timestamp(),
            'audit_source_sha256': sha(__file__), 'exact_statistics_fixtures': 4,
            'future_and_other_prefix_denominator_isolation_fixtures': 1,
            'event_order_and_partial_line_fixtures': 3, 'complete_cache_accounting_fixtures': 1,
            'independent_helper_source_hashes': PURE_DEPENDENCIES,
            'raw_performance_records_read': 0, 'old_response_values_parsed': 0,
            'sampler_calls': 0, 'rng_calls': 0,
            'scope': 'Deterministic arithmetic fixtures only; no performance study.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('fixtures', 'prepared', 'stream', 'full'), required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--pre-audit', type=Path)
    parser.add_argument('--world-index', type=int)
    parser.add_argument('--cache-directory', type=Path)
    parser.add_argument('--world-audits', type=Path, nargs=3)
    parser.add_argument('--poll-seconds', type=float, default=10)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    if args.output.exists():
        raise FileExistsError(args.output)
    if not args.output.is_relative_to(ROOT):
        parser.error('Audit output must remain inside the research directory')
    if args.mode != 'fixtures':
        if args.source is None:
            parser.error('--source is required')
        args.source = args.source.resolve()
        if not args.source.is_relative_to(ROOT) or args.output.is_relative_to(args.source):
            parser.error('Read the study inside ROOT and save audit output outside it')
    if args.mode in ('stream', 'full'):
        if args.pre_audit is None:
            parser.error('--pre-audit is required')
        args.pre_audit = args.pre_audit.resolve()
    if args.mode == 'stream':
        if args.world_index not in range(3) or args.cache_directory is None or not 0 < args.poll_seconds <= 60:
            parser.error('Use --world-index 0..2, --cache-directory, and poll seconds in (0,60]')
        args.cache_directory = args.cache_directory.resolve()
        if not args.cache_directory.is_relative_to(ROOT) or args.cache_directory.is_relative_to(args.source):
            parser.error('Audit cache must stay inside ROOT and outside the read-only study')
    if args.mode == 'full' and args.world_audits is None:
        parser.error('--world-audits requires the three completed stream reports')
    try:
        if args.mode == 'fixtures':
            result = fixtures()
        elif args.mode == 'prepared':
            result = prepared_audit(args.source)
        elif args.mode == 'stream':
            result = stream_audit(args.source, args.pre_audit, args.world_index,
                                  args.cache_directory, args.output, args.poll_seconds)
        else:
            result = full_audit(args.source, args.pre_audit, [p.resolve() for p in args.world_audits])
        if args.mode != 'stream':
            save(args.output, result)
    except BaseException as exc:
        if not args.output.exists():
            save(args.output, {'status': 'failed', 'audit_mode': args.mode, 'checked_at_utc': timestamp(),
                'audit_source_sha256': sha(__file__), 'exception_type': type(exc).__name__, 'exception': str(exc),
                'scope': 'Incomplete audit; retain partial caches. This record is not a performance-study result.',
                'sampler_calls': 0, 'rng_calls': 0})
        raise
    print(json.dumps({'status': result['status'], 'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
