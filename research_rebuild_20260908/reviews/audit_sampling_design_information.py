"""Independent, response-free exact audit of the fixed sampling-design study.

No production module is imported. Gaussian elimination, candidate enumeration,
matrix summaries, all principal minors, and provenance checks are reconstructed
here. Historical response/statistic/recommendation files are never opened.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (60, 240, 960)
INITIAL = (0, 4, 20, 100, 500, 2500)
OLD = ROOT / 'outputs/regression_joint_likelihood_serial'
VALIDATOR = ROOT / 'audit/regression_lr_delivery_validation.json'
VALIDATOR_HASH = 'beefc8487a8e5b99ccae04752548730d48f201b2a717690a1e16c4727fa29045'
OLD_HASHES = {
    'public_model.json': '8aa04692255e4b865f0c7033a77e73341856d9ca1ffe05575fd4237beabfff2e',
    'prepared_designs.json': '21ca2cae79b681f3f004d36b4c24e7677a5d8c810c02f300db98c0ad28a38829',
}
METHODS = ('existing_fixed_order', 'greedy_information_order')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def field(path, name):
    """Decode exactly one indentation-two top-level member, not other fields."""
    text = Path(path).read_text(encoding='utf-8')
    matches = list(re.finditer(r'(?m)^  "' + re.escape(name) + r'":\s*', text))
    assert len(matches) == 1, (str(path), name)
    return json.JSONDecoder().raw_decode(text, matches[0].end())[0]


def serial(value):
    if isinstance(value, F):
        return str(value)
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


def multiply(a, b):
    return [[sum((a[i][k] * b[k][j] for k in range(len(b))), F(0))
             for j in range(len(b[0]))] for i in range(len(a))]


def inverse_det(matrix):
    """Independent exact Gauss-Jordan elimination with signed row pivots."""
    n = len(matrix)
    a = [[F(x) for x in row] + [F(i == j) for j in range(n)]
         for i, row in enumerate(matrix)]
    determinant = F(1)
    for j in range(n):
        pivot = next((i for i in range(j, n) if a[i][j]), None)
        if pivot is None:
            raise ValueError('Singular matrix')
        if pivot != j:
            a[pivot], a[j] = a[j], a[pivot]
            determinant = -determinant
        value = a[j][j]
        determinant *= value
        a[j] = [x / value for x in a[j]]
        for i in range(n):
            if i != j and a[i][j]:
                value = a[i][j]
                a[i] = [x - value * y for x, y in zip(a[i], a[j])]
    return [row[n:] for row in a], determinant


def determinant(matrix):
    n = len(matrix)
    if n == 0:
        return F(1)
    a = [list(map(F, row)) for row in matrix]
    result = F(1)
    for j in range(n):
        pivot = next((i for i in range(j, n) if a[i][j]), None)
        if pivot is None:
            return F(0)
        if pivot != j:
            a[pivot], a[j] = a[j], a[pivot]
            result = -result
        value = a[j][j]
        result *= value
        for i in range(j + 1, n):
            factor = a[i][j] / value
            for k in range(j + 1, n):
                a[i][k] -= factor * a[j][k]
    return result


def principal_minors(matrix):
    n = len(matrix)
    return [{'mask': mask, 'indices': [i for i in range(n) if mask >> i & 1],
             'determinant_exact': determinant([[matrix[i][j] for j in range(n) if mask >> j & 1]
                                              for i in range(n) if mask >> i & 1])}
            for mask in range(1, 1 << n)]


def integer_adjugate(matrix):
    inverse, det = inverse_det(matrix)
    assert det.denominator == 1 and det > 0
    adj = [[x * det for x in row] for row in inverse]
    assert all(x.denominator == 1 for row in adj for x in row)
    adj = [[int(x) for x in row] for row in adj]
    det = int(det)
    assert multiply(matrix, adj) == [[det * (i == j) for j in range(6)] for i in range(6)]
    return adj, det


def physical_public_data():
    f = [(4,) + controls for controls in product(range(5), repeat=5)]
    scales = [208 + 4*a - a*a - 8*r - 6*b - 7*d - 4*h
              for _, a, r, b, d, h in f]
    assert len(f) == 3125 and min(scales) > 0
    return f, scales


def allowed_historical_inputs():
    assert sha(VALIDATOR) == VALIDATOR_HASH
    assert field(VALIDATOR, 'status') == 'passed'
    hashes = field(VALIDATOR, 'file_sha256')
    for name, expected in OLD_HASHES.items():
        assert sha(OLD / name) == expected
        assert hashes[(OLD / name).relative_to(ROOT).as_posix()] == expected
    features = field(OLD / 'public_model.json', 'features')
    scales = field(OLD / 'public_model.json', 'scales')
    prepared = load(OLD / 'prepared_designs.json')
    order = prepared['960']['sampling_keys']
    assert len(order) == len(set(order)) == 960
    assert all(type(k) is int and 0 <= k < 3125 for k in order)
    for n in BUDGETS:
        assert prepared[str(n)]['sampling_keys'] == order[:n]
    vectors, integers = physical_public_data()
    assert [list(map(F, row)) for row in features] == [[F(x, 4) for x in row] for row in vectors]
    assert list(map(F, scales)) == [F(s, 400) for s in integers]
    # A separately audited older p6 public record supplies a cross-generation check.
    previous = ROOT / 'outputs/regression_information_ablation'
    audit = load(ROOT / 'reviews/regression_information_pre_execution_audit.json')
    assert audit['status'] == 'passed'
    for name in ('public_models.json', 'prepared_designs.json'):
        assert sha(previous / name) == audit['prepared_input_hashes'][name]
    # Only decode the p6 public arm; known-slope offsets and any true means are excluded.
    prior_public = field(previous / 'public_models.json', 'unknown_slopes_ellipsoid')
    prior_design = field(previous / 'prepared_designs.json', 'unknown_slopes_ellipsoid')
    assert prior_public['features'] == features and prior_public['scales'] == scales
    for n in BUDGETS:
        assert prior_design[str(n)]['sampling_keys'] == order[:n]
    return vectors, integers, order, {
        'historical_delivery_validation_sha256': VALIDATOR_HASH,
        'direct_public_input_hashes': OLD_HASHES,
        'older_public_input_hashes': {name: sha(previous/name) for name in ('public_models.json', 'prepared_designs.json')},
        'public_designs_reconstructed': 3125,
        'old_distinct_design_sequence_count': 1,
        'old_prefix_length': 960,
        'old_prefixes_checked': list(BUDGETS),
    }


def integer_matrix(keys, vectors, scales, common):
    out = [[0] * 6 for _ in range(6)]
    for key in keys:
        f = vectors[key]
        weight = 10000 * (common // (scales[key] ** 2))
        for i in range(6):
            for j in range(6):
                out[i][j] += weight * f[i] * f[j]
    return out


def add_key(matrix, key, vectors, scales, common):
    f = vectors[key]
    weight = 10000 * (common // (scales[key] ** 2))
    return [[matrix[i][j] + weight*f[i]*f[j] for j in range(6)] for i in range(6)]


def all_candidates(adj, remaining, vectors, scales):
    """Exact full enumeration; symmetric quadratic form is expanded independently."""
    coefficients = [adj[i][j] * (1 if i == j else 2) for i in range(6) for j in range(i, 6)]
    best_n, best_d = -1, 1
    second_n, second_d = None, None
    ties = []
    count = 0
    for key in remaining:
        f = vectors[key]
        numerator = sum(c*f[i]*f[j] for c, (i, j) in zip(coefficients, UPPER_PAIRS))
        denominator = scales[key] ** 2
        count += 1
        sign = numerator*best_d - best_n*denominator
        if sign > 0:
            if best_n >= 0:
                second_n, second_d = best_n, best_d
            best_n, best_d = numerator, denominator
            ties = [key]
        elif sign == 0:
            ties.append(key)
        elif second_n is None or numerator*second_d > second_n*denominator:
            second_n, second_d = numerator, denominator
    assert ties
    best = F(best_n, best_d)
    second = None if second_n is None else F(second_n, second_d)
    runner_up = best if len(ties) > 1 else second
    return ties[0], best, ties, runner_up, second, count


UPPER_PAIRS = tuple((i, j) for i in range(6) for j in range(i, 6))


def independent_row(keys, vectors, scales, common):
    matrix = integer_matrix(keys, vectors, scales, common)
    adj, det = integer_adjugate(matrix)
    covariance = [[F(x*common, det) for x in row] for row in adj]
    information = [[F(x, common) for x in row] for row in matrix]
    assert multiply(information, covariance) == [[F(i == j) for j in range(6)] for i in range(6)]
    h = [sum((F(f[i]*f[j], 16)*covariance[i][j] for i in range(6) for j in range(6)), F(0)) for f in vectors]
    ell = [x*F(160000, s*s) for x, s in zip(h, scales)]
    assert all(F(0) < ell[k] <= 1 for k in keys)
    assert sum((ell[k] for k in keys), F(0)) == 6
    assert information[0][0] == sum((F(160000, scales[k]**2) for k in keys), F(0))
    return {'keys': list(keys), 'A': matrix, 'adj': adj, 'detA': det,
            'M': information, 'C': covariance, 'detM': F(det, common**6),
            'h': h, 'ell': ell}


def check_prepared(source):
    vectors, scales, order, previous = allowed_historical_inputs()
    ready = load(source/'ready.json')
    predecessor_hashes = {(OLD/name).relative_to(ROOT).as_posix():digest for name,digest in OLD_HASHES.items()}
    predecessor_hashes[VALIDATOR.relative_to(ROOT).as_posix()] = VALIDATOR_HASH
    assert ready['predecessor_hashes'] == predecessor_hashes
    assert set(ready['input_hashes']) == {'protocol.json','public_inputs.json'}
    for name, digest in ready['new_source_hashes'].items():
        assert sha(ROOT/name) == digest, name
        assert sha(source/'source_snapshot'/name) == digest, name
    for name, digest in ready['input_hashes'].items():
        assert sha(source/name) == digest, name
    inputs = load(source/'public_inputs.json')
    assert set(inputs) == {'candidate_keys','features','scales','old_order_prefix960','budgets','public_identity'}
    assert inputs['candidate_keys'] == list(range(3125))
    assert list(map(F, inputs['scales'])) == [F(s,400) for s in scales]
    assert [[F(x) for x in row] for row in inputs['features']] == [[F(x,4) for x in row] for row in vectors]
    assert inputs['old_order_prefix960'] == order
    assert inputs['budgets'] == list(BUDGETS)
    assert inputs['public_identity'] == public_digest(vectors,scales)
    protocol = load(source/'protocol.json')
    expected = {'role':'deterministic_public_information_diagnostic_after_development',
                'methods':list(METHODS),'budgets':list(BUDGETS),'decision_dimensions':5,
                'levels_per_dimension':[5]*5,'design_count':3125,'mean_parameter_count':6,
                'unknown_parameters_including_variance':7,'initial_keys':list(INITIAL),
                'expected_added_steps':954,'expected_candidate_scores':2520945,
                'expected_rows':6,'expected_same_budget_comparisons':3,'compute_workers':1,
                'execution_body_time_limit_seconds':1800,'response_values_parsed':0,
                'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}
    for name,value in expected.items():
        assert protocol[name] == value, name
    assert protocol['new_source_hashes'] == ready['new_source_hashes']
    assert protocol['predecessor_hashes'] == predecessor_hashes
    for name in ('response_values_parsed','new_simulator_calls','new_fits','new_recommendations'):
        assert ready[name] == 0
    common = math.lcm(*(s*s for s in scales))
    initial = integer_matrix(INITIAL, vectors, scales, common)
    adj, det = integer_adjugate(initial)
    assert det > 0
    return {'status': 'passed', 'prepared_ready_sha256': sha(source/'ready.json'),
            'prepared_input_hashes': ready['input_hashes'], 'new_source_hashes': ready['new_source_hashes'],
            'predecessor_checks': previous, 'initial_rank_exact': 6,
            'initial_keys': list(INITIAL), 'initial_determinant_exact': str(det),
            'source_files_checked': len(ready['new_source_hashes']),
            'public_information_only': True}, (vectors, scales, order, common, protocol, ready)


def matrix_digest(matrix):
    strings = [[str(x) for x in row] for row in matrix]
    return hashlib.sha256(json.dumps(strings, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def public_digest(vectors, scales):
    record = {'features':[[str(F(x,4)) for x in row] for row in vectors],
              'scales':[str(F(s,400)) for s in scales],
              'feature_integer_unit':4,'scale_integer_unit':400}
    return hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True,
                                     separators=(',',':')).encode('utf-8')).hexdigest()


def same_matrix(observed, expected):
    assert [[F(x) for x in row] for row in observed] == expected


def check_statistics(record, values, *, require_mean=True):
    low, high = min(values), max(values)
    assert F(record['minimum_exact']) == low
    assert F(record['maximum_exact']) == high
    if require_mean:
        assert F(record['mean_exact']) == sum(values, F(0)) / len(values)
    else:
        assert 'mean_exact' not in record
    assert record['minimum_keys'] == [i for i, x in enumerate(values) if x == low]
    assert record['maximum_keys'] == [i for i, x in enumerate(values) if x == high]


def check_state(record, matrix, adj, det, keys, common, evaluations):
    assert record['sampling_keys'] == list(keys)
    assert record['budget'] == len(keys)
    assert record['steps_completed'] == len(keys)-6
    assert record['candidate_scores_evaluated'] == evaluations
    same_matrix(record['integer_matrix_exact'], matrix)
    same_matrix(record['integer_adjugate_exact'], adj)
    assert F(record['integer_determinant_exact']) == det
    assert F(record['lcm_scale_squares_exact']) == common
    assert record['matrix_sha256'] == matrix_digest(matrix)
    assert record['adjugate_identity_verified'] is True


def check_row(record, expected, scales, common):
    keys = expected['keys']
    n = len(keys)
    assert record['budget'] == record['unique_key_count'] == n
    assert record['rank_exact'] == 6 and record['sampling_keys'] == keys
    for name, key in (('precision_matrix_exact','M'), ('covariance_factor_exact','C'),
                      ('integer_matrix_exact','A'), ('integer_adjugate_exact','adj')):
        same_matrix(record[name], expected[key])
    assert F(record['integer_determinant_exact']) == expected['detA']
    assert F(record['determinant_exact']) == expected['detM']
    assert F(record['lcm_scale_squares_exact']) == common
    assert record['matrix_sha256'] == matrix_digest(expected['A'])
    assert list(map(F, record['h_exact'])) == expected['h']
    assert list(map(F, record['ell_exact'])) == expected['ell']
    check_statistics(record['h_statistics'], expected['h'])
    check_statistics(record['ell_statistics'], expected['ell'])
    assert F(record['hat_trace_exact']) == 6
    assert F(record['in_sample_mean_hat_exact']) == F(6,n)
    assert F(record['M00_exact']) == expected['M'][0][0]
    assert record['residual_degrees'] == n-6
    assert F(record['variance_multiplier_estimator_squared_cv_exact']) == F(2,n-6)
    assert F(record['selected_scale_minimum_exact']) == F(min(scales[k] for k in keys),400)
    assert F(record['selected_scale_maximum_exact']) == F(max(scales[k] for k in keys),400)
    for name in ('inverse_identity_verified','positive_definite_verified','in_sample_hat_bounds_verified'):
        assert record[name] is True
    assert record['response_values_read'] == record['new_simulator_calls'] == 0


def check_comparison(record, old, new, *, recovered=False):
    assert record['budget'] == len(old['keys']) == len(new['keys'])
    assert record['old_matrix_sha256'] == matrix_digest(old['A'])
    assert record['new_matrix_sha256'] == matrix_digest(new['A'])
    difference = [[x-y for x,y in zip(a,b)] for a,b in zip(old['C'],new['C'])]
    same_matrix(record['covariance_difference_exact'], difference)
    minors = principal_minors(difference)
    assert record['principal_minors'] == serial(minors)
    assert record['covariance_difference_psd'] == all(x['determinant_exact'] >= 0 for x in minors)
    ratios = [b/a for a,b in zip(old['h'],new['h'])]
    assert list(map(F, record['h_pointwise_new_over_old_exact'])) == ratios
    check_statistics(record['h_pointwise_ratio_statistics'], ratios, require_mean=not recovered)
    assert record['h_decreased_count'] == sum(b<a for a,b in zip(old['h'],new['h']))
    assert record['h_equal_count'] == sum(b==a for a,b in zip(old['h'],new['h']))
    assert record['h_increased_count'] == sum(b>a for a,b in zip(old['h'],new['h']))
    assert F(record['h_mean_new_over_old_exact']) == sum(new['h'],F(0))/sum(old['h'],F(0))
    assert F(record['h_maximum_new_over_old_exact']) == max(new['h'])/max(old['h'])
    assert F(record['determinant_new_over_old_exact']) == new['detM']/old['detM']
    assert record['response_values_read'] == record['new_simulator_calls'] == 0
    return {'budget':record['budget'], 'h_decreased_count':record['h_decreased_count'],
            'h_equal_count':record['h_equal_count'], 'h_increased_count':record['h_increased_count'],
            'covariance_difference_psd':record['covariance_difference_psd'],
            'h_mean_new_over_old_exact':record['h_mean_new_over_old_exact'],
            'h_maximum_new_over_old_exact':record['h_maximum_new_over_old_exact'],
            'determinant_new_over_old_exact':record['determinant_new_over_old_exact']}


def check_full(source, context, recovery=None):
    vectors, scales, old_order, common, protocol, ready = context
    identity = public_digest(vectors,scales)
    steps = [json.loads(line) for line in (source/'selection_steps.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(steps) == 954
    keys = list(INITIAL)
    selected = set(keys)
    matrix = integer_matrix(keys, vectors, scales, common)
    adj, det = integer_adjugate(matrix)
    initial_record = load(source/'initial_state.json')
    assert initial_record['public_identity'] == identity
    check_state(initial_record, matrix, adj, det, keys, common, 0)
    evaluations, tie_steps = 0, 0
    greedy_prefixes = {}
    step_checks_started = time.monotonic()
    for index, record in enumerate(steps, 1):
        assert record['public_identity'] == identity
        winner, score, ties, runner, second, count = all_candidates(
            adj, (k for k in range(3125) if k not in selected), vectors, scales)
        factor = F(10000*common,det)
        assert record['step_index'] == index
        assert record['selected_key'] == winner
        assert record['budget_before'] == len(keys) and record['budget_after'] == len(keys)+1
        assert record['candidates_evaluated'] == count == 3125-len(keys)
        evaluations += count
        assert record['cumulative_candidates_evaluated'] == evaluations
        assert F(record['winning_score_exact']) == factor*score
        assert F(record['winning_rank_score_exact']) == score
        assert record['winning_tie_keys'] == ties and record['tie_count'] == len(ties)
        assert (None if record['runner_up_score_exact'] is None else F(record['runner_up_score_exact'])) == (None if runner is None else factor*runner)
        assert (None if record['second_distinct_score_exact'] is None else F(record['second_distinct_score_exact'])) == (None if second is None else factor*second)
        assert F(record['determinant_before_exact']) == det
        assert record['matrix_before_sha256'] == matrix_digest(matrix)
        after = add_key(matrix,winner,vectors,scales,common)
        adj_after, det_after = integer_adjugate(after)
        assert det_after == det*(1+factor*score)
        assert F(record['determinant_after_exact']) == det_after
        assert F(record['determinant_ratio_exact']) == F(det_after,det)
        assert record['matrix_after_sha256'] == matrix_digest(after)
        assert record['adjugate_identity_verified'] is True and record['determinant_update_verified'] is True
        tie_steps += len(ties)>1
        keys.append(winner)
        selected.add(winner)
        matrix, adj, det = after, adj_after, det_after
        if len(keys) in BUDGETS:
            greedy_prefixes[len(keys)] = list(keys)
        if index % 100 == 0:
            print(json.dumps({'independently_checked_steps':index,'candidate_scores':evaluations}), flush=True)
    assert len(keys) == len(set(keys)) == 960 and evaluations == 2520945
    assert matrix == integer_matrix(keys,vectors,scales,common)
    selected_record = load(source/'selected_order.json')
    assert selected_record['public_identity'] == identity
    check_state(selected_record,matrix,adj,det,keys,common,evaluations)
    step_seconds = time.monotonic()-step_checks_started
    independent = {}
    row_hashes, comparison_hashes, comparisons = {}, {}, []
    comparison_source = source if recovery is None else recovery
    for method in METHODS:
        for n in BUDGETS:
            sample = old_order[:n] if method == METHODS[0] else greedy_prefixes[n]
            row = independent_row(sample,vectors,scales,common)
            path = source/'rows'/f'{method}_n{n}.json'
            actual = load(path)
            assert actual['public_identity'] == identity
            assert actual.get('method',method) == method
            check_row(actual,row,scales,common)
            independent[method,n] = row
            row_hashes[path.relative_to(source).as_posix()] = sha(path)
    for n in BUDGETS:
        path = comparison_source/'comparisons'/f'n{n}.json'
        actual = load(path)
        assert actual['public_identity'] == identity
        comparisons.append(check_comparison(actual,independent[METHODS[0],n],independent[METHODS[1],n],recovered=recovery is not None))
        comparison_hashes[path.relative_to(comparison_source).as_posix()] = sha(path)
    # Within-order covariance monotonicity is distinct from cross-order dominance.
    within_order = []
    for method in METHODS:
        for a,b in zip(BUDGETS,BUDGETS[1:]):
            ca,cb = independent[method,a]['C'], independent[method,b]['C']
            difference = [[x-y for x,y in zip(u,v)] for u,v in zip(ca,cb)]
            minors = principal_minors(difference)
            assert all(x['determinant_exact'] >= 0 for x in minors)
            within_order.append({'method':method,'budgets':[a,b],'all_63_principal_minors_nonnegative':True})
    output = {'status':'passed', 'selection_steps_checked':954,
              'candidate_scores_independently_recomputed':evaluations, 'tie_steps':tie_steps,
              'rows_checked':6, 'full_h_entries_checked':18750, 'full_ell_entries_checked':18750,
              'cross_method_principal_minors_checked':189, 'within_order_principal_minors_checked':252,
              'old_distinct_sequences':1, 'new_distinct_sequences':1,
              'exact_comparison_results':comparisons,'within_order_covariance_checks':within_order,
              'row_hashes':row_hashes,'comparison_hashes':comparison_hashes,
              'selection_steps_sha256':sha(source/'selection_steps.jsonl'),
              'results_sha256':sha(comparison_source/'results.json'),'summary_sha256':sha(comparison_source/'summary.json'),
              'full_enumeration_seconds':step_seconds,
              'independence_scope':'new exact Fraction elimination and complete integer-quadratic enumeration; no production scoring or matrix functions'}
    if recovery is None:
        output.update(check_execution_bindings(source, steps, keys, evaluations, row_hashes, comparison_hashes))
    else:
        output.update(check_recovery_execution_bindings(source,recovery,steps,keys,evaluations,row_hashes,comparison_hashes))
    return output


def check_execution_bindings(source, steps, keys, evaluations, row_hashes, comparison_hashes):
    ready = load(source/'ready.json')
    started = load(source/'started.json')
    summary = load(source/'summary.json')
    checkpoint = load(source/'checkpoint.json')
    rows = load(source/'results.json')
    assert started['ready_sha256'] == sha(source/'ready.json')
    pre_path = Path(started['pre_audit_path'])
    pre = load(pre_path)
    assert sha(pre_path) == started['pre_audit_sha256']
    assert pre['status'] == 'passed' and pre['prepared_ready_sha256'] == sha(source/'ready.json')
    assert pre['audit_source_sha256'] == sha(__file__)
    assert started['body_timer_excludes_pre_execution_source_checks'] is True
    assert summary['status'] == 'complete_public_information_diagnostic'
    assert summary['budgets'] == list(BUDGETS) and summary['methods'] == list(METHODS)
    assert summary['rows'] == rows
    expected_keys = [(method,n) for method in METHODS for n in BUDGETS]
    assert [(x['method'],x['budget']) for x in rows] == expected_keys
    assert len({x['path'] for x in rows}) == 6
    for item in rows:
        path = f"rows/{item['method']}_n{item['budget']}.json"
        assert item['path'] == path and item['sha256'] == row_hashes[path]
    assert [x['budget'] for x in summary['comparisons']] == list(BUDGETS)
    for item in summary['comparisons']:
        path = f"comparisons/n{item['budget']}.json"
        assert item['path'] == path and item['sha256'] == comparison_hashes[path]
    assert summary['selected_order_sha256'] == sha(source/'selected_order.json')
    assert summary['selection_steps_sha256'] == sha(source/'selection_steps.jsonl')
    expected_counts = {'initial_design_keys':6,'steps_completed':954,
                       'candidate_scores_evaluated':evaluations,'rows_completed':6,
                       'comparisons_completed':3,'response_values_parsed':0,
                       'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}
    for name,value in expected_counts.items():
        assert summary['counts'][name] == value
    # The producer records successful trace writes separately from computed steps.
    assert summary['counts']['selection_records_saved'] == len(steps)
    assert checkpoint['counts'] == summary['counts']
    assert checkpoint['status'] == 'complete' and checkpoint['selected_keys'] == list(keys)
    assert summary['overall_research_goal_achieved'] is False and summary['submission_ready'] is False
    stamps = [ready['prepared_at_utc'],started['started_at_utc'],summary['completed_at_utc'],checkpoint['updated_at_utc']]
    stamps = [datetime.fromisoformat(x) for x in stamps]
    assert stamps == sorted(stamps)
    times = [row['elapsed_seconds'] for row in steps]
    assert all(math.isfinite(x) and x >= 0 for x in times) and times == sorted(times)
    assert all(math.isfinite(row['step_seconds']) and 0 <= row['step_seconds'] <= row['elapsed_seconds'] for row in steps)
    assert 0 <= times[-1] <= summary['execution_body_seconds'] <= checkpoint['execution_body_seconds'] < 1800
    for name in ('failure.json','resource_limit.json','preparation_failure.json','incomplete_state.json'):
        assert not (source/name).exists(), name
    assert not (source/'events.jsonl').exists() # No separate event log is claimed.
    return {'started_sha256':sha(source/'started.json'),
            'selected_order_sha256':sha(source/'selected_order.json'),
            'checkpoint_sha256':sha(source/'checkpoint.json'),
            'pre_execution_audit_sha256':sha(pre_path),
            'execution_body_seconds':summary['execution_body_seconds'],
            'recorded_counts_checked':summary['counts'],
            'execution_sequence_scope':'read-only source control-flow review, ready/start bindings, all saved step records, monotone recorded elapsed times, six-row/three-comparison hash indexes and final checkpoint; no separate event log or physical durability attestation'}


def check_retained_failure(source):
    assert sha(source/'ready.json')=='77beb4fae00552742ceeef6c2e28866f687ec7d9763ae21c48cb7a8fab856516'
    assert sha(source/'failure.json')=='8f9cd11df508c8b6d12455b4aa65ee5bcc9ec5bd10f581d34b038b7727c6e54b'
    failure = load(source/'failure.json')
    checkpoint = load(source/'checkpoint.json')
    started = load(source/'started.json')
    original_pre = Path(started['pre_audit_path'])
    assert sha(original_pre) == started['pre_audit_sha256']
    audit = load(original_pre)
    original_auditor = ROOT/'reviews/sampling_design_pre_execution_audit_source_snapshot.py'
    assert audit['audit_source_sha256'] == sha(original_auditor) == '534e12decfee4c4027473ad22f8a944d57a6f568ee1a352da843b37560038c44'
    assert audit['status']=='passed' and audit['prepared_ready_sha256']==sha(source/'ready.json')
    assert started['ready_sha256']==sha(source/'ready.json')
    assert failure['status']=='failed' and failure['exception']=='ValueError'
    assert '4300 digits' in failure['message'] and 'integer string conversion' in failure['message']
    expected = {'initial_design_keys':6,'steps_completed':954,'selection_records_saved':954,
                'candidate_scores_evaluated':2520945,'rows_completed':6,'comparisons_completed':0,
                'response_values_parsed':0,'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}
    assert failure['counts']==expected and checkpoint['counts']==expected
    assert checkpoint['status']=='failed' and failure['no_automatic_retry'] is True
    assert len(checkpoint['selected_keys'])==len(set(checkpoint['selected_keys']))==960
    assert load(source/'incomplete_state.json')==load(source/'selected_order.json')
    assert checkpoint['selected_keys']==load(source/'selected_order.json')['sampling_keys']
    assert len(list((source/'rows').glob('*.json')))==6
    assert len(list((source/'comparisons').glob('*.json')))==0
    assert not (source/'summary.json').exists() and not (source/'results.json').exists()
    assert 0 <= checkpoint['execution_body_seconds'] <= failure['execution_body_seconds'] < 1800
    return {'retained_failure_sha256':sha(source/'failure.json'),
            'original_checkpoint_sha256':sha(source/'checkpoint.json'),
            'original_started_sha256':sha(source/'started.json'),
            'original_pre_execution_audit_sha256':sha(original_pre),
            'original_pre_execution_auditor_snapshot_sha256':sha(original_auditor),
            'original_counts':expected,'original_execution_body_seconds':failure['execution_body_seconds'],
            'recovery_reason':'non-predeclared arithmetic mean of full pointwise variance ratios exceeded Python integer-to-string digit limit; selection and six design rows completed',
            'original_directory_remains_failed':True}


def check_recovery_prepared(source,recovery):
    assert source != recovery
    failure_checks = check_retained_failure(source)
    original_ready = load(source/'ready.json')
    names = ['ready.json','failure.json','started.json','selection_steps.jsonl','selected_order.json',
             'initial_state.json','checkpoint.json','incomplete_state.json','public_inputs.json','protocol.json']
    names += [f'rows/{method}_n{n}.json' for method in METHODS for n in BUDGETS]
    inherited = {(source/name).relative_to(ROOT).as_posix():sha(source/name) for name in names}
    inherited.update(original_ready['predecessor_hashes'])
    inherited.update(original_ready['new_source_hashes'])
    inherited.update({(source/'source_snapshot'/name).relative_to(ROOT).as_posix():digest
                      for name,digest in original_ready['new_source_hashes'].items()})
    ready = load(recovery/'ready.json')
    assert ready['inherited_hashes']==inherited
    assert ready['original_ready_sha256']==sha(source/'ready.json')
    assert ready['input_hashes']=={'protocol.json':sha(recovery/'protocol.json')}
    assert set(ready['new_source_hashes'])=={
        'research_v3/finalize_sampling_design_information.py',
        'research_v3/tests/test_sampling_design_finalizer.py',
        'reviews/sampling_design_recovery_protocol.md',
        'reviews/sampling_design_recovery_scope_review.md'}
    for name,digest in ready['new_source_hashes'].items():
        assert sha(ROOT/name)==digest and sha(recovery/'source_snapshot'/name)==digest
    for name,digest in inherited.items():
        assert sha(ROOT/name)==digest
    protocol=load(recovery/'protocol.json')
    expected={'role':'finish_prescribed_comparisons_from_preserved_public_rows',
              'source_directory':source.relative_to(ROOT).as_posix(),'budgets':list(BUDGETS),'methods':list(METHODS),
              'original_failure_sha256':sha(source/'failure.json'),'original_ready_sha256':sha(source/'ready.json'),
              'previous_execution_body_seconds':failure_checks['original_execution_body_seconds'],
              'total_execution_body_time_limit_seconds':1800,
              'omitted_extra_field':'h_pointwise_ratio_statistics.mean_exact',
              'recomputed_selection_steps':0,'recomputed_matrix_rows':0,'new_comparisons':3,
              'response_values_parsed':0,'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}
    for name,value in expected.items():
        assert protocol[name]==value, name
    assert protocol['remaining_execution_body_time_limit_seconds']==1800-protocol['previous_execution_body_seconds']
    assert protocol['new_source_hashes']==ready['new_source_hashes']
    assert protocol['inherited_hashes']==inherited
    assert datetime.fromisoformat(load(source/'failure.json')['recorded_at_utc'])<=datetime.fromisoformat(ready['prepared_at_utc'])
    return {'status':'passed','prepared_ready_sha256':sha(recovery/'ready.json'),
            'original_prepared_ready_sha256':sha(source/'ready.json'),
            'prepared_input_hashes':ready['input_hashes'],
            'recovery_new_source_hashes':ready['new_source_hashes'],
            'inherited_hashes':inherited,'inherited_files_checked':len(inherited),
            'source_directory':source.relative_to(ROOT).as_posix(),
            'recovery_directory':recovery.relative_to(ROOT).as_posix(),
            **failure_checks}


def check_recovery_execution_bindings(source,recovery,steps,keys,evaluations,row_hashes,comparison_hashes):
    # Rechecking every inherited hash after mathematical work binds both phases.
    prepared=check_recovery_prepared(source,recovery)
    ready=load(recovery/'ready.json')
    original_ready=load(source/'ready.json')
    original_started=load(source/'started.json')
    original_checkpoint=load(source/'checkpoint.json')
    failure=load(source/'failure.json')
    started=load(recovery/'started.json')
    summary=load(recovery/'summary.json')
    checkpoint=load(recovery/'checkpoint.json')
    rows=load(recovery/'results.json')
    assert started['ready_sha256']==sha(recovery/'ready.json')
    pre_path=Path(started['pre_audit_path'])
    pre=load(pre_path)
    assert sha(pre_path)==started['pre_audit_sha256']
    assert pre['status']=='passed' and pre['prepared_ready_sha256']==sha(recovery/'ready.json')
    assert pre['original_prepared_ready_sha256']==sha(source/'ready.json')
    assert pre['audit_source_sha256']==sha(__file__)
    assert started['source_directory']==summary['source_directory']==source.relative_to(ROOT).as_posix()
    assert started['previous_execution_body_seconds']==summary['previous_execution_body_seconds']==failure['execution_body_seconds']
    assert summary['original_failure_sha256']==sha(source/'failure.json')
    assert summary['status']=='complete_public_information_diagnostic'
    assert summary['public_identity']==load(source/'public_inputs.json')['public_identity']
    assert summary['methods']==list(METHODS) and summary['budgets']==list(BUDGETS)
    assert summary['rows']==rows
    assert [(x['method'],x['budget']) for x in rows]==[(m,n) for m in METHODS for n in BUDGETS]
    for item in rows:
        path=f"rows/{item['method']}_n{item['budget']}.json"
        assert item['path']==path and item['sha256']==row_hashes[path]
    assert [x['budget'] for x in summary['comparisons']]==list(BUDGETS)
    for item in summary['comparisons']:
        path=f"comparisons/n{item['budget']}.json"
        assert item['path']==path and item['sha256']==comparison_hashes[path]
        assert load(recovery/path)['unprescribed_pointwise_ratio_mean_omitted'] is True
    assert summary['selected_order_sha256']==sha(source/'selected_order.json')
    assert summary['selection_steps_sha256']==sha(source/'selection_steps.jsonl')
    counts=dict(failure['counts']);counts['comparisons_completed']=3
    new_counts={'steps_completed':0,'candidate_scores_evaluated':0,'matrix_rows_computed':0,
                'comparisons_completed':3,'response_values_parsed':0,'new_simulator_calls':0,
                'new_fits':0,'new_recommendations':0}
    assert summary['counts']==checkpoint['counts']==counts
    assert summary['new_counts']==checkpoint['new_counts']==new_counts
    assert counts['candidate_scores_evaluated']==evaluations and counts['selection_records_saved']==len(steps)
    assert original_checkpoint['selected_keys']==list(keys) and checkpoint['status']=='complete'
    assert summary['overall_research_goal_achieved'] is False and summary['submission_ready'] is False
    stamps=[original_ready['prepared_at_utc'],original_started['started_at_utc'],
            failure['recorded_at_utc'],ready['prepared_at_utc'],started['started_at_utc'],
            summary['completed_at_utc'],checkpoint['updated_at_utc']]
    stamps=[datetime.fromisoformat(x) for x in stamps]
    assert stamps==sorted(stamps)
    times=[r['elapsed_seconds'] for r in steps]
    assert times==sorted(times) and all(math.isfinite(t) and t>=0 for t in times)
    assert all(math.isfinite(r['step_seconds']) and 0<=r['step_seconds']<=r['elapsed_seconds'] for r in steps)
    assert times[-1]<=original_checkpoint['execution_body_seconds']<=failure['execution_body_seconds']
    previous=failure['execution_body_seconds']
    # Separate monotonic-clock calls legitimately yield slightly different sums.
    assert 0<=summary['recovery_execution_body_seconds']<=checkpoint['recovery_execution_body_seconds']
    assert previous+summary['recovery_execution_body_seconds']<=summary['execution_body_seconds']+1e-6
    assert summary['execution_body_seconds']<=checkpoint['cumulative_execution_body_seconds']<1800
    assert previous+checkpoint['recovery_execution_body_seconds']<=checkpoint['cumulative_execution_body_seconds']+1e-6
    for name in ('failure.json','resource_limit.json','selection_steps.jsonl','selected_order.json','initial_state.json'):
        assert not (recovery/name).exists(),name
    assert not (recovery/'rows').exists()
    assert not (recovery/'events.jsonl').exists() and not (source/'events.jsonl').exists()
    prepared.update({'started_sha256':sha(recovery/'started.json'),
                     'selected_order_sha256':sha(source/'selected_order.json'),
                     'checkpoint_sha256':sha(recovery/'checkpoint.json'),
                     'pre_execution_audit_sha256':sha(pre_path),
                     'recorded_counts_checked':counts,'recovery_new_counts_checked':new_counts,
                     'recovery_execution_body_seconds':summary['recovery_execution_body_seconds'],
                     'execution_body_seconds':summary['execution_body_seconds'],
                     'execution_sequence_scope':'retained failed first execution, original trace and six rows, separately prepared comparison-only recovery, inherited file hashes checked before and after full exact audit, both starts and final indexes/checkpoint; recorded chronology not a physical durability attestation'})
    return prepared


def fixtures():
    a = [[F(2),F(1)], [F(1),F(3)]]
    inv, det = inverse_det(a)
    assert det == 5 and inv == [[F(3,5),F(-1,5)], [F(-1,5),F(2,5)]]
    assert determinant([[0, 1], [1, 0]]) == -1
    assert determinant([[1, 1], [1, 1]]) == 0
    assert all(row['determinant_exact'] >= 0 for row in principal_minors([[1,1],[1,1]]))
    assert any(row['determinant_exact'] < 0 for row in principal_minors([[1,2],[2,1]]))
    vectors = [(1,0,0,0,0,0), (0,1,0,0,0,0), (2,0,0,0,0,0)]
    winner, best, ties, runner, second, count = all_candidates(
        [[int(i==j) for j in range(6)] for i in range(6)], range(3), vectors, [1,1,2])
    assert (winner,best,ties,runner,second,count) == (0,F(1),[0,1,2],F(1),None,3)
    vectors = [(1,0,0,0,0,0), (2,0,0,0,0,0), (0,2,0,0,0,0)]
    winner,best,ties,runner,second,count = all_candidates(
        [[int(i==j) for j in range(6)] for i in range(6)], range(3), vectors, [1,1,1])
    assert (winner,best,ties,runner,second,count) == (1,F(4),[1,2],F(4),F(1),3)
    vector = [1,2,3,4,5,6]
    six = [[int(i==j)+vector[i]*vector[j] for j in range(6)] for i in range(6)]
    adj, det = integer_adjugate(six)
    assert det == 92
    assert adj == [[92*int(i==j)-vector[i]*vector[j] for j in range(6)] for i in range(6)]
    false_leading = [[F(0) for _ in range(6)] for _ in range(6)]
    for i in range(1,6):
        false_leading[i][i] = -1 if i == 1 else 1
    assert all(determinant([row[:n] for row in false_leading[:n]]) == 0 for n in range(1,7))
    assert any(x['determinant_exact'] < 0 for x in principal_minors(false_leading))
    return {'status':'passed','fixture_groups':9,'raw_response_values_parsed':0,'sampler_calls':0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('fixtures','prepared','full','recovery-prepared','recovery-full'), required=True)
    parser.add_argument('--source', type=Path, default=ROOT/'outputs/sampling_design_information')
    parser.add_argument('--recovery', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Audit output already exists')
    started = time.monotonic()
    if args.mode == 'fixtures':
        result = fixtures()
    else:
        result, context = check_prepared(args.source.resolve())
        if args.mode.startswith('recovery-'):
            if args.recovery is None:
                raise ValueError('Recovery modes require --recovery')
            result['original_prepared_ready_sha256']=result['prepared_ready_sha256']
            result.update(check_recovery_prepared(args.source.resolve(),args.recovery.resolve()))
            if args.mode=='recovery-full':
                result.update(check_full(args.source.resolve(),context,args.recovery.resolve()))
        elif args.mode == 'full':
            result.update(check_full(args.source.resolve(), context))
    result.update({'checked_at_utc': datetime.now(timezone.utc).isoformat(),
                   'audit_source_sha256': sha(__file__), 'audit_mode': args.mode,
                   'elapsed_seconds': time.monotonic()-started,
                   'raw_response_values_parsed': 0, 'estimated_statistics_read': 0,
                   'recommendation_records_read': 0, 'sampler_calls': 0,
                   'production_modules_imported': [],
                   'exact_scope': 'source binding, public geometry, exact rational matrices and comparisons; no statistical outcomes',
                   'floating_scope': 'display-only numerical diagnostics if present'})
    save(args.output, result)
    print(json.dumps({'status': result['status'], 'mode': args.mode,
                      'output': str(args.output), 'elapsed_seconds': result['elapsed_seconds']}))


if __name__ == '__main__':
    main()
