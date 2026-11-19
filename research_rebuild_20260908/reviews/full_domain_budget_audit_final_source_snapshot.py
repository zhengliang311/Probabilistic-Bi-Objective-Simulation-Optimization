"""Independent audit of the one-observation-per-design full-domain study.

Only frozen independent audit mathematics is reused. No production inference,
sampler, recommendation, or calibration implementation is imported. A new raw
file is decoded only after its three recommendation artifacts are complete.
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
VIEW_SPECS = (('existing_fixed_order', 960), ('greedy_information_order', 960), ('full_domain', 3125))
METHODS = tuple(method for method, _ in VIEW_SPECS)
RHOS = ('1/2', '4/5', '9/10', '1')
ENTROPY_NAMESPACE = (20260910, 1500910)
PURE_DEPENDENCIES = {
    'reviews/audit_sampling_design_performance.py': 'f2e843de76ece1e707952c3cf1cc610e82c2b768f39b3cdee1c2a4105d52d7ae',
    'reviews/audit_regression_lr_output.py': 'cb8f30540f3442880591285918a221fde949f0edb632a86008183c0f9327650d',
    'reviews/audit_regression_information_output.py': 'e4d8175a7e8c539487a2ca1c2ea069eedb292bd170136125ed60e37b7c0244c1',
    'reviews/audit_medium_budget_pre_execution.py': 'e37f94e437b923ce66fd03994bb7f208dc79ee4e321bb9c7660853d4e11d115b',
}
mp.mp.dps = 90


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def serial(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, mp.mpf):
        return mp.nstr(value, 70)
    if isinstance(value, dict):
        return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(v) for v in value]
    return value


def save(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as handle:
        json.dump(serial(value), handle, ensure_ascii=False, indent=2, allow_nan=False)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def independent_helpers():
    for name, expected in PURE_DEPENDENCIES.items():
        assert sha(ROOT/name) == expected, name
    spec = importlib.util.spec_from_file_location('frozen_independent_sampling_performance_helpers',
        ROOT/'reviews/audit_sampling_design_performance.py')
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    return old, old.independent_lr_helpers()


def public_bundle_check(model, orders, prepared, calibration, old, *, reconstruct=True):
    features, scales, objectives = old.public_formula()
    assert tuple(tuple(map(F, r)) for r in model['features']) == features
    assert tuple(map(F, model['scales'])) == scales
    assert tuple(tuple(map(F, r)) for r in model['objectives']) == objectives
    assert tuple(map(F, model['offsets'])) == (F(0),)*3125
    assert tuple(map(F, model['intercept_bounds'])) == (F(-7, 10), F(-1, 5))
    assert tuple(map(F, model['variance_bounds'])) == (F(1, 2), F(8, 5))
    assert model['capacity'] == 3 and model['regression_rank'] == 6 and model['slope_domain'] == 'R^5'
    assert model['reference'] == ['1', '1']
    assert model['public_identity'] == digest({k: v for k, v in model.items() if k != 'public_identity'})
    assert set(orders) == set(prepared) == set(METHODS)
    assert set(calibration) == {'960', '3125'}
    designs = {}
    for method, n in VIEW_SPECS:
        keys = tuple(orders[method])
        assert len(keys) == len(set(keys)) == n and all(type(k) is int and k in range(3125) for k in keys)
        if method == 'full_domain':
            assert keys == tuple(range(3125))
        assert set(prepared[method]) == {str(n)}
        record = prepared[method][str(n)]
        assert record['sample_size'] == n and record['regression_rank'] == 6 and record['degrees'] == n-6
        assert record['public_identity'] == model['public_identity'] and record['sampling_keys'] == list(keys)
        assert record['prepared_identity'] == digest({k: v for k, v in record.items() if k != 'prepared_identity'})
        assert record['geometry_columns'] == ['leverage', 'intercept_covariance', 'slope_leverage', 'conditional_leverage']
        matrix = tuple(tuple(map(F, row)) for row in record['precision_matrix_exact'])
        inverse = tuple(tuple(map(F, row)) for row in record['inverse_precision_exact'])
        geometry = tuple(tuple(map(F, row)) for row in record['design_geometry_exact'])
        assert len(geometry) == 3125 and all(len(row) == 4 for row in geometry)
        if reconstruct:
            rebuilt = old.public_design(features, scales, keys)
            assert rebuilt['matrix'] == matrix and rebuilt['inverse'] == inverse and rebuilt['geometry'] == geometry
        designs[method] = {n: {'keys': keys, 'features': features, 'matrix': matrix, 'inverse': inverse,
                               'geometry': geometry, 'prepared_identity': record['prepared_identity']}}
    assert len(set(orders[METHODS[0]]) & set(orders[METHODS[1]])) == 293
    return {'model': model, 'orders': {m: tuple(orders[m]) for m in METHODS},
        'features': features, 'scales': scales, 'objectives': objectives,
        'designs_by_method': designs, 'calibration': calibration, 'union_keys': tuple(range(3125))}


def risk_data_by_view(data, helpers):
    answer = {}
    for method, n in VIEW_SPECS:
        designs = data['designs_by_method'][method]
        answer[method] = {'model': data['model'], 'designs': designs, 'calibration': data['calibration'],
            'objectives': data['objectives'], 'scales': data['scales'],
            '_mp_geometry': {n: tuple(tuple(helpers.m(x) for x in row) for row in designs[n]['geometry'])},
            '_mp_scales': tuple(helpers.m(s) for s in data['scales']), '_hv_cache': {}}
    return answer


def exact_view_statistics(raw_values, keys, covariance, features, scales):
    """Exact WLS and SSE from this view's binary64 responses only."""
    keys = tuple(keys)
    assert len(set(keys)) == len(keys) and set(keys) <= set(raw_values)
    assert all(isinstance(raw_values[k], F) for k in keys)
    denominator = math.lcm(*(raw_values[k].denominator for k in keys))
    weights = tuple(1/scales[k]**2 for k in keys)
    weight_denominator = math.lcm(*(x.denominator for x in weights))
    rhs_integer, square_integer = [0]*6, 0
    for key, weight in zip(keys, weights):
        response_integer = raw_values[key]*denominator
        assert response_integer.denominator == 1
        yi = response_integer.numerator; wi = int(weight*weight_denominator)
        phi_integer = tuple(int(4*x) for x in features[key])
        assert tuple(F(x, 4) for x in phi_integer) == features[key]
        for j in range(6):
            rhs_integer[j] += wi*phi_integer[j]*yi
        square_integer += wi*yi*yi
    rhs = tuple(F(v, 4*weight_denominator*denominator) for v in rhs_integer)
    bhat = tuple(sum((covariance[i][j]*rhs[j] for j in range(6)), F(0)) for i in range(6))
    sse = F(square_integer, weight_denominator*denominator**2)-sum((rhs[j]*bhat[j] for j in range(6)), F(0))
    assert sse >= 0
    return bhat, sse


def exact_statistics(raw_values, data):
    return {(method, n): exact_view_statistics(raw_values, data['orders'][method],
        data['designs_by_method'][method][n]['inverse'], data['features'], data['scales'])
        for method, n in VIEW_SPECS}


def bound_path(directory, relative):
    directory = Path(directory).resolve()
    path = (directory/relative).resolve()
    assert path.is_relative_to(directory)
    return path


def bound_hashes(directory, hashes):
    for name, expected in hashes.items():
        assert sha(bound_path(directory, name)) == expected, name


def authenticate(source):
    source = Path(source).resolve(); assert source.is_relative_to(ROOT)
    ready = read(source/'ready.json')
    assert ready['status'] == 'prepared'
    bound_hashes(ROOT, ready['predecessor_hashes'])
    bound_hashes(ROOT, ready['new_source_hashes'])
    bound_hashes(source/'source_snapshot', ready['new_source_hashes'])
    bound_hashes(source, ready['input_hashes'])
    for name, expected in PURE_DEPENDENCIES.items():
        assert ready['new_source_hashes'][name] == expected
    assert ready['new_source_hashes']['reviews/audit_full_domain_budget.py'] == sha(__file__)
    return ready


def load_public(source, old, *, reconstruct):
    return public_bundle_check(read(source/'public_model.json'), read(source/'orders.json'),
        read(source/'prepared_designs.json'), read(source/'calibration.json'), old, reconstruct=reconstruct)


def prepared_audit(source):
    tick = time.monotonic(); source = source.resolve()
    ready = authenticate(source)
    assert not (source/'worlds').exists()
    old, helpers = independent_helpers()
    preserved_path = ROOT/'audit/full_domain_budget_preservation_precheck.json'
    preserved = read(preserved_path)
    assert preserved['status'] == 'passed'
    validation_name = 'audit/acceptance_gap_delivery_validation.json'
    assert sha(ROOT/validation_name) == preserved['source_validation_sha256']
    for name, expected in ready['predecessor_hashes'].items():
        if name == preserved_path.relative_to(ROOT).as_posix():
            assert expected == sha(preserved_path)
        elif name == validation_name:
            assert expected == preserved['source_validation_sha256']
        else:
            assert expected == preserved['file_sha256'][name]
    protocol = read(source/'protocol.json')
    for key, value in {'world_count': 3, 'replications_per_world': 64, 'maximum_union_size': 3125,
        'new_scalar_responses': 600000, 'unique_method_key_reads': 968640, 'view_response_reads': 968640,
        'repeated_budget_view_reads': 0, 'new_statistics_updates': 968640, 'new_recommendations': 576,
        'compute_processes': 3, 'per_world_body_seconds_limit': 14400, 'primary_tests': 6,
        'max_evaluations_per_design': 12, 'new_independent_confirmation_samples': 0, 'N960_overlap': 293}.items():
        assert protocol[key] == value, key
    assert protocol['methods'] == list(METHODS) and protocol['views'] == [list(v) for v in VIEW_SPECS]
    assert protocol['budgets'] == [960, 3125] and protocol['new_stream_namespace'] == list(ENTROPY_NAMESPACE)
    assert protocol['bit_generator'] == 'PCG64' and protocol['primary_rho'] == '9/10'
    assert protocol['secondary_rhos'] == ['1/2', '4/5', '1']
    assert protocol['test'] == 'two-sided exact conditional McNemar' and protocol['multiplicity'] == 'Holm'
    assert F(protocol['family_error_exact']) == F(1, 20)
    assert F(protocol['optimization_tolerance_exact']) == F(1, 10**8) and F(protocol['risk_quantum_exact']) == F(1, 10**12)
    data = load_public(source, old, reconstruct=True)
    previous = ROOT/'outputs/sampling_design_performance'
    previous_orders, previous_prepared = read(previous/'orders.json'), read(previous/'prepared_designs.json')
    for method in METHODS[:2]:
        assert data['orders'][method] == tuple(previous_orders[method])
        assert read(source/'prepared_designs.json')[method]['960'] == previous_prepared[method]['960']
    assert data['calibration']['960'] == read(previous/'calibration.json')['960']
    assert sha(source/'public_model.json') == ready['predecessor_hashes']['outputs/sampling_design_performance/public_model.json']
    assert sha(source/'evaluation_inputs/geometry.json') == ready['predecessor_hashes']['outputs/sampling_design_performance/evaluation_inputs/geometry.json']
    # Exact nested-information identities, not an assertion about random regions.
    full_m = data['designs_by_method']['full_domain'][3125]['matrix']
    for method in METHODS[:2]:
        subset = set(data['orders'][method]); excluded = set(range(3125))-subset
        prefix_m = data['designs_by_method'][method][960]['matrix']
        for i in range(6):
            for j in range(6):
                positive_gram_entry = sum((data['features'][k][i]*data['features'][k][j]/data['scales'][k]**2 for k in excluded), F(0))
                assert full_m[i][j]-prefix_m[i][j] == positive_gram_entry
    cdf_checks = helpers.calibration_check(data['calibration']['3125'], 3125)
    newc = data['calibration']['3125']
    assert F(newc['residual_gamma_shape_exact']) == F(3119, 2) and newc['half_integer_recurrence_terms'] == 1559
    assert newc['search_cdf_requests'] == 24 and newc['endpoint_record_requests'] == 2
    assert newc['total_cdf_requests'] == 26 and newc['distinct_cdf_arguments'] == 24
    assert newc['kernel_cache_hits_during_calibration']+newc['kernel_cache_misses_during_calibration'] == 26
    assert 0 <= newc['kernel_cache_misses_during_calibration'] <= 24
    for edge in ('lower_cdf_record', 'upper_cdf_record'):
        assert F(newc[edge]['residual_gamma_shape_exact']) == F(3119, 2)
        assert newc[edge]['half_integer_recurrence_terms'] == 1559
    previous_audit = read(ROOT/'reviews/sampling_design_performance_output_independent_audit.json')
    assert previous_audit['status'] == 'passed' and previous_audit['audit_unresolved_count'] == 0
    truth = read(source/'evaluation_inputs/geometry.json')
    portfolio_count = 0
    for w, expected in enumerate((F(5367, 10000), F(16749, 40000), F(11041, 32000))):
        row = truth['worlds'][w]
        assert row['world_index'] == w and row['uncertain_keys'] == []
        assert row['feasible_keys'] == row['possibly_feasible_keys']
        hv, keys, frontier, count = helpers.optimum(data['objectives'], row['feasible_keys'])
        assert hv == F(row['optimum_lower_exact']) == F(row['optimum_upper_exact']) == expected
        portfolio_count += count
    return {'status': 'passed', 'audit_mode': 'prepared', 'checked_at_utc': timestamp(),
        'source_directory': source.relative_to(ROOT).as_posix(), 'prepared_ready_sha256': sha(source/'ready.json'),
        'prepared_input_hashes': ready['input_hashes'], 'source_hashes': ready['new_source_hashes'],
        'predecessor_hashes': ready['predecessor_hashes'], 'audit_source_sha256': sha(__file__),
        'independent_helper_source_hashes': PURE_DEPENDENCIES, 'public_designs_exactly_rebuilt': 3,
        'full_domain_directions_exactly_rebuilt': 9375, 'direction_components_exactly_rebuilt': 37500,
        'nested_information_Gram_identities_checked': 2, 'unchanged_960_calibration_source_bound': True,
        'new_calibration_records_checked': 1, 'independent_90_digit_calibration_cdf_evaluations': cdf_checks,
        'new_calibration_request_accounting': {key: newc[key] for key in ('search_cdf_requests',
            'endpoint_record_requests', 'total_cdf_requests', 'distinct_cdf_arguments',
            'kernel_cache_hits_during_calibration', 'kernel_cache_misses_during_calibration')},
        'new_critical_upper_exact': newc['c_upper'],
        'new_critical_upper_independent_cdf': mp.nstr(helpers.independent_cdf(F(newc['c_upper']), 3125), 80),
        'truth_portfolios_independently_enumerated': portfolio_count,
        'old_response_values_parsed': 0, 'old_statistics_imported': 0, 'raw_response_values_parsed': 0,
        'sampler_calls': 0, 'rng_calls': 0, 'elapsed_seconds': time.monotonic()-tick,
        'exact_scope': 'Three Gram/inverse matrices and full direction geometries; two unchanged prefixes; nested Gram identities and all provenance links.',
        'high_precision_scope': 'New odd-df calibration by direct 90-digit convolution and monotone root checks; not a second outward proof.'}


def check_pre_audit(source, path):
    report = read(path)
    assert report['status'] == 'passed' and report['audit_mode'] == 'prepared'
    assert report['prepared_ready_sha256'] == sha(source/'ready.json') and report['audit_source_sha256'] == sha(__file__)
    assert report['prepared_input_hashes'] == read(source/'ready.json')['input_hashes']
    return report


def new_raw_records(path, world, replication, data):
    """Check saved binary64 arithmetic; no pseudorandom stream regeneration."""
    entropy = [*ENTROPY_NAMESPACE, world, replication]
    stream_id = hashlib.sha256(json.dumps(entropy, separators=(',', ':')).encode()).hexdigest()
    beta = ((F(-11, 20), F(-2, 5), F(-3, 10))[world], F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50))
    values = {}
    with path.open(encoding='utf-8') as handle:
        for ordinal, line in enumerate(handle, 1):
            assert line.endswith('\n') and line.strip() and ordinal <= 3125
            row = json.loads(line); key = ordinal-1
            assert type(row['key']) is int and row['key'] == key and key not in values
            assert row['world_index'] == world and row['replication'] == replication
            assert row['scalar_call_index'] == row['cumulative_scalar_calls'] == ordinal and row['new_scalar_calls'] == 1
            assert row['seed_entropy'] == entropy and row['stream_id'] == stream_id
            assert row['bit_generator'] == 'PCG64' and row['normal_source'] == 'numpy_generator_standard_normal'
            assert row['generation_order'] == 'ascending_authorized_union_key'
            z, y = float.fromhex(row['standard_normal_hex']), float.fromhex(row['response_hex'])
            assert math.isfinite(z) and math.isfinite(y)
            assert z.hex() == row['standard_normal_hex'] and y.hex() == row['response_hex']
            mean = sum((a*b for a, b in zip(data['features'][key], beta)), F(0))
            assert (float(mean)+float(data['scales'][key])*z).hex() == y.hex()
            values[key] = F.from_float(y)
    assert tuple(values) == tuple(range(3125))
    return values, {'raw_response_values_parsed': 3125, 'saved_standard_normal_values_parsed': 3125,
        'unique_world_replication_key_identities': 3125, 'raw_sha256': sha(path), 'stream_id': stream_id}


def complete_event_blocks(path):
    if not path.exists():
        return []
    blocks, current = [], []
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            if not line.endswith('\n'):
                break
            item = json.loads(line); current.append(item)
            if item['event'] == 'replication_completed':
                blocks.append(current); current = []
    return blocks


def check_event_block(block, world, replication):
    events = ['raw_reserved', 'raw_saved']+['statistics_saved', 'recommendation_saved']*3+[
        'all_three_recommendations_saved', 'evaluation_saved', 'replication_completed']
    assert [x['event'] for x in block] == events
    assert all(x['world_index'] == world and x['replication'] == replication for x in block)
    for i, (method, n) in enumerate(VIEW_SPECS):
        assert all(x['method'] == method and x['budget'] == n for x in block[2+2*i:4+2*i])
    assert block[-3]['recommendations'] == [{k: v for k, v in block[3+2*i].items() if k != 'event'} for i in range(3)]


def check_cache_counts(counts, *, finished=False):
    for key, expected in {'scalar_calls_attempted': 3125, 'scalar_draws_completed': 3125,
        'authorized_union_key_count': 3125, 'prefix_views_created': 3, 'view_response_reads': 5045,
        'unique_method_key_reads': 5045, 'repeated_budget_view_reads': 0,
        'distinct_cached_keys_returned': 3125, 'new_scalar_responses': 3125,
        'failed': False, 'failed_key': None}.items():
        assert counts[key] == expected, key
    if finished:
        assert counts['new_statistics_updates'] == 5045 and counts['new_recommendations'] == 3


def verify_replication(source, world, replication, block, data, risk_data, old, helpers):
    tick = time.monotonic(); shard = source/'worlds'/f'world{world}'
    check_event_block(block, world, replication)
    artifacts = {}
    def artifact(name, expected):
        path = bound_path(shard, name)
        assert sha(path) == expected
        artifacts[name] = expected
        return path
    reservation = read(artifact(block[0]['path'], block[0]['sha256']))
    entropy = [*ENTROPY_NAMESPACE, world, replication]
    stream_id = hashlib.sha256(json.dumps(entropy, separators=(',', ':')).encode()).hexdigest()
    assert reservation['world_index'] == world and reservation['replication'] == replication
    assert reservation['union_keys'] == list(range(3125))
    assert reservation['reserved_count'] == block[0]['reserved_count'] == 3125
    assert reservation['actual_draws_at_reservation'] == 0
    assert reservation['seed_entropy'] == entropy and reservation['stream_id'] == stream_id
    assert block[1]['count'] == 3125
    for item in block[-3]['recommendations']:
        artifact(item['recommendation_path'], item['recommendation_sha256'])
        artifact(item['statistics_path'], item['statistics_sha256'])
    values, raw_check = new_raw_records(artifact(block[1]['path'], block[1]['sha256']), world, replication, data)
    exact_states = exact_statistics(values, data)
    numeric = old.numerical_counters(); numerical_abstentions = 0
    expected_rows, numerical_records = [], []
    for i, (method, n) in enumerate(VIEW_SPECS):
        se, re = block[2+2*i], block[3+2*i]
        snapshot = read(artifact(se['path'], se['sha256']))
        rec = read(artifact(re['recommendation_path'], re['recommendation_sha256']))
        design = data['designs_by_method'][method][n]
        for obj in (snapshot, rec):
            assert obj['world_index'] == world and obj['replication'] == replication
            assert obj['method'] == method and obj['budget'] == n
            assert obj['public_identity'] == data['model']['public_identity']
            assert obj['prepared_identity'] == design['prepared_identity']
            assert obj['raw_path'] == block[1]['path'] and obj['raw_sha256'] == block[1]['sha256']
        assert rec['statistics_path'] == re['statistics_path'] == se['path']
        assert rec['statistics_sha256'] == re['statistics_sha256'] == se['sha256']
        assert rec['inference_seconds'] == re['inference_seconds'] and rec['inference_seconds'] >= 0
        assert snapshot['new_statistics_updates'] == se['new_statistics_updates'] == n
        assert snapshot['cumulative_statistics_updates'] == n
        old.statistic_snapshot_check(snapshot, exact_states[method, n], n)
        old.statistic_snapshot_check(rec, exact_states[method, n], n)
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
                    'method': method, 'budget': n,
                    'reason': 'Independent midpoint trace comparison needs review; a conservative interval fallback is not automatically a production error.',
                    'assertion': str(exc)})
            if rec['empty_parameter_intersection']:
                assert F(rec['hypervolume_exact']) == 0
        numerical_records.append({'method': method, 'budget': n, 'saved_grid_entries': len(rec['upper_risk_grid']),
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
    assert block[-2]['rows'] == 3 and evaluation == expected_rows
    check_cache_counts(block[-3]['cache_counts'])
    assert block[-3]['new_statistics_updates'] == 5045
    check_cache_counts(block[-1]['counts'], finished=True)
    assert block[-1]['counts']['evaluation_seconds'] == block[-2]['evaluation_seconds']
    return {'status': 'passed' if not numeric['audit_unresolved'] else 'audit_unresolved',
        'world_index': world, 'replication': replication, 'checked_at_utc': timestamp(),
        'prepared_ready_sha256': sha(source/'ready.json'), 'audit_source_sha256': sha(__file__),
        'event_block_sha256': digest(block), 'artifact_hashes': artifacts,
        'raw_check': raw_check, 'exact_coefficient_intervals_checked': 18,
        'exact_sse_intervals_checked': 3, 'recommendations_checked': 3,
        'numerical_abstention_records': numerical_abstentions, 'numerical_checks': numeric,
        'per_recommendation_numeric_scope': numerical_records, 'evaluation_rows': evaluation,
        'pair_counts': block[-1]['counts'], 'elapsed_seconds': time.monotonic()-tick}


def stream_audit(source, pre_audit, world, cache_directory, output, poll_seconds=10):
    assert type(world) is int and world in range(3)
    authenticate(source); check_pre_audit(source, pre_audit)
    old, helpers = independent_helpers()
    data = load_public(source, old, reconstruct=False)
    risk_data = risk_data_by_view(data, helpers)
    cache_directory.mkdir(parents=True, exist_ok=True)
    shard = source/'worlds'/f'world{world}'; cache_hashes = {}; tick = time.monotonic()
    for replication in range(64):
        while True:
            if (shard/'failure.json').exists():
                raise RuntimeError('Producer failed; preserve partial audit without substituting successful cases')
            blocks = complete_event_blocks(shard/'events.jsonl')
            if len(blocks) > replication:
                break
            time.sleep(poll_seconds)
        block = blocks[replication]; path = cache_directory/f'rep{replication:02d}.json'
        if path.exists():
            cached = read(path)
            assert cached['audit_source_sha256'] == sha(__file__) and cached['prepared_ready_sha256'] == sha(source/'ready.json')
            assert cached['event_block_sha256'] == digest(block)
            assert cached['world_index'] == world and cached['replication'] == replication
            bound_hashes(shard, cached['artifact_hashes'])
        else:
            cached = verify_replication(source, world, replication, block, data, risk_data, old, helpers)
            save(path, cached)
        cache_hashes[path.relative_to(ROOT).as_posix()] = sha(path)
        print(json.dumps({'world_index': world, 'replications_independently_checked': replication+1,
            'status': cached['status'], 'elapsed_seconds': time.monotonic()-tick}), flush=True)
    while not (shard/'complete.json').exists():
        if (shard/'failure.json').exists():
            raise RuntimeError('Producer failed after the complete audit prefix')
        time.sleep(poll_seconds)
    completion = read(shard/'complete.json')
    for stem in ('results', 'summary', 'events'):
        assert sha(shard/(stem+('.jsonl' if stem == 'events' else '.json'))) == completion[stem+'_sha256']
    records = [read(ROOT/path) for path in cache_hashes]
    result = {'status': 'passed' if all(r['status'] == 'passed' for r in records) else 'audit_unresolved',
        'audit_mode': 'stream-world', 'world_index': world, 'checked_at_utc': timestamp(),
        'prepared_ready_sha256': sha(source/'ready.json'), 'audit_source_sha256': sha(__file__),
        'pre_execution_audit_sha256': sha(pre_audit), 'cache_hashes': cache_hashes,
        'world_completion_sha256': sha(shard/'complete.json'), 'recommendations_checked': 192,
        'raw_response_values_parsed': sum(r['raw_check']['raw_response_values_parsed'] for r in records),
        'full_risk_grid_entries_checked': sum(r['numerical_checks']['full_grid_entries_checked'] for r in records),
        'audit_unresolved_count': sum(len(r['numerical_checks']['audit_unresolved']) for r in records),
        'sampler_calls': 0, 'rng_calls': 0, 'old_response_values_parsed': 0,
        'elapsed_seconds_including_producer_wait': time.monotonic()-tick}
    save(output, result)
    return result


def summary_check(summary, rows, old, helpers):
    expected = {(w, rep, n, method) for w in range(3) for rep in range(64) for method, n in VIEW_SPECS}
    index = {(r['world_index'], r['replication'], r['budget'], r['method']): r for r in rows}
    assert len(rows) == len(index) == 576 and set(index) == expected
    for row in rows:
        assert all(type(row[k]) is int for k in ('world_index', 'replication', 'budget'))
        assert all(type(row[k]) is bool for k in ('unsafe', 'empty', 'empty_parameter_intersection', 'numerical_abstention'))
        assert set(row['safe_quality_success']) == set(RHOS)
        assert all(type(x) is bool for x in row['safe_quality_success'].values())
        assert type(row['accepted_count']) is int and 0 <= row['accepted_count'] <= 3125
        hv, loss, ratio = (F(row[k]) for k in ('feasible_hypervolume_exact', 'feasible_hypervolume_loss_exact', 'relative_hypervolume_exact'))
        assert hv >= 0 and loss >= 0 and hv+loss > 0 and ratio == hv/(hv+loss)
        assert not row['empty'] or (not row['unsafe'] and hv == 0)
        assert all(row['safe_quality_success'][rho] == (not row['empty'] and not row['unsafe'] and ratio >= F(rho)) for rho in RHOS)
    cells = {(r['world_index'], r['method'], r['budget']): r for r in summary['cells']}
    assert len(cells) == len(summary['cells']) == 9 and set(cells) == {(w, m, n) for w in range(3) for m, n in VIEW_SPECS}
    for (w, method, n), cell in cells.items():
        chosen = [index[w, rep, n, method] for rep in range(64)]
        assert cell['replications'] == 64
        for field in ('unsafe', 'empty'):
            old.binomial_check(cell[field], sum(r[field] for r in chosen), helpers)
        count = sum(r['unsafe'] for r in chosen)
        if count == 64:
            assert cell['unsafe']['pointwise_one_sided_95_upper'] == 1
        else:
            helpers._prior.beta_check(cell['unsafe']['pointwise_one_sided_95_upper'], count+1, 64-count, .95)
        assert set(cell['success']) == set(RHOS)
        for rho in RHOS:
            old.binomial_check(cell['success'][rho], sum(r['safe_quality_success'][rho] for r in chosen), helpers)
        assert cell['safe_nonempty_count'] == sum(not r['unsafe'] and not r['empty'] for r in chosen)
        for field in ('empty_parameter_intersection', 'numerical_abstention'):
            assert cell[field+'_count'] == sum(r[field] for r in chosen)
        assert cell['ambiguous_numeric_designs_abstained'] == sum(r['ambiguous_numeric_designs_abstained'] for r in chosen)
        for field in ('feasible_hypervolume', 'relative_hypervolume', 'feasible_hypervolume_loss'):
            values = tuple(F(r[field+'_exact']) for r in chosen)
            mean = sum(values, F(0))/64
            assert F(cell['mean_'+field+'_exact']) == mean
            old.close(cell['mean_'+field], mean); old.moments_check(cell[field+'_statistics'], values)
        old.close(cell['mean_accepted_count'], F(sum(r['accepted_count'] for r in chosen), 64))
        old.close(cell['mean_inference_seconds'], sum(r['inference_seconds'] for r in chosen)/64)
        for field in ('nonconverged_design_count', 'missing_finite_lower_count', 'reliable_point_evaluations', 'complete_risk_grid_design_count'):
            assert cell[field+'_total'] == sum(r[field] for r in chosen)
    pairs = {(r['world_index'], r['prefix_method'], r['rho']): r for r in summary['budget_pairs']}
    assert len(pairs) == len(summary['budget_pairs']) == 24
    assert set(pairs) == set(product(range(3), METHODS[:2], RHOS))
    pvalues = {}
    for (w, method, rho), pair in pairs.items():
        assert pair['prefix_budget'] == 960 and pair['full_budget'] == 3125 and pair['replications'] == 64
        prefix = [index[w, rep, 960, method] for rep in range(64)]
        full = [index[w, rep, 3125, 'full_domain'] for rep in range(64)]
        aa, bb = [r['safe_quality_success'][rho] for r in prefix], [r['safe_quality_success'][rho] for r in full]
        full_only = sum(b and not a for a, b in zip(aa, bb)); prefix_only = sum(a and not b for a, b in zip(aa, bb))
        both = sum(a and b for a, b in zip(aa, bb))
        assert (pair['full_only_success'], pair['prefix_only_success'], pair['both_success'], pair['both_failure']) == (full_only, prefix_only, both, 64-full_only-prefix_only-both)
        diff = F(full_only-prefix_only, 64)
        assert F(pair['paired_difference_exact']) == diff; old.close(pair['paired_difference'], diff)
        assert pair['comparison_role'] == ('primary' if rho == '9/10' else 'prespecified_secondary_no_new_hypothesis_test')
        for field in ('feasible_hypervolume', 'relative_hypervolume'):
            values = [F(b[field+'_exact'])-F(a[field+'_exact']) for a, b in zip(prefix, full)]
            assert F(pair['paired_'+field+'_difference_exact']) == sum(values, F(0))/64
            old.moments_check(pair['paired_'+field+'_difference_statistics'], values)
            for label, number in (('worsened', sum(v < 0 for v in values)), ('equal', sum(v == 0 for v in values)), ('improved', sum(v > 0 for v in values))):
                assert pair[field+'_'+label+'_count'] == number
        if rho == '9/10':
            pvalues[w, method] = old.exact_paired_p(full_only, prefix_only)
    adjusted = old.holm(pvalues)
    tests = {(r['world_index'], r['prefix_method']): r for r in summary['primary_tests']}
    assert len(tests) == len(summary['primary_tests']) == 6 and set(tests) == set(pvalues)
    ordered = sorted(pvalues, key=lambda key: (pvalues[key], key))
    for key, test in tests.items():
        pair = pairs[*key, '9/10']
        for field in ('prefix_budget', 'full_budget', 'rho', 'full_only_success', 'prefix_only_success'):
            assert test[field] == pair[field]
        assert F(test['p_exact']) == pvalues[key] and F(test['adjusted_p_exact']) == adjusted[key]
        assert type(test['reject']) is bool and test['reject'] == (adjusted[key] <= F(1, 20))
        assert test['sorted_rank'] == ordered.index(key)+1
    primary = summary['primary_analysis']
    assert primary == {'rho': '9/10', 'test': 'two-sided exact conditional McNemar', 'family_size': 6,
        'multiplicity': 'Holm', 'family_error_exact': '1/20', 'secondary_rhos': ['1/2', '4/5', '1'], 'zero_discordance_p_exact': '1'}
    return {'complete_rows_checked': 576, 'binomial_cells_checked': 9,
        'paired_budget_quality_comparisons_checked': 24, 'exact_primary_tests_and_Holm_checked': 6,
        'primary_pvalues_exact': {str(k): str(v) for k, v in pvalues.items()},
        'holm_adjusted_pvalues_exact': {str(k): str(v) for k, v in adjusted.items()}}


def full_audit(source, pre_audit, world_reports):
    tick = time.monotonic(); ready = authenticate(source); check_pre_audit(source, pre_audit)
    old, helpers = independent_helpers()
    completion = read(source/'complete.json')
    assert completion['status'] == 'completed' and completion['ready_sha256'] == sha(source/'ready.json')
    assert completion['results_sha256'] == sha(source/'results.json') and completion['summary_sha256'] == sha(source/'summary.json')
    bound_hashes(source, completion['world_artifact_hashes'])
    reports = {read(path)['world_index']: (path, read(path)) for path in world_reports}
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
        assert len(blocks) == 64 and sum(map(len, blocks)) == 704
        assert len((shard/'events.jsonl').read_bytes().splitlines()) == 704
        assert len(report['cache_hashes']) == 64
        indexed = {}
        for name, expected in report['cache_hashes'].items():
            assert sha(bound_path(ROOT, name)) == expected
            row = read(ROOT/name)
            assert row['world_index'] == world and row['replication'] not in indexed
            indexed[row['replication']] = row; cache_hashes[name] = expected
        assert set(indexed) == set(range(64))
        current_rows, pair_counts = [], []
        for rep in range(64):
            cached = indexed[rep]; check_event_block(blocks[rep], world, rep)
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
        assert summary['replications_completed'] == 64 and summary['new_recommendations'] == 192
        assert summary['new_scalar_responses'] == 200000 and summary['pair_counts'] == pair_counts
        assert summary['ready_sha256'] == sha(source/'ready.json') and summary['pre_audit_sha256'] == sha(pre_audit)
        old.close(summary['inference_seconds_sum'], sum(r['inference_seconds'] for r in current_rows))
        all_rows.extend(row | {'world_directory': f'worlds/world{world}'} for row in current_rows)
        for name in ('started.json', 'events.jsonl', 'results.json', 'summary.json', 'complete.json'):
            shard_hashes[f'worlds/world{world}/{name}'] = sha(shard/name)
    rows, summary = read(source/'results.json'), read(source/'summary.json')
    assert rows == all_rows and summary['status'] == 'completed'
    for name, expected in {'new_scalar_responses': 600000, 'new_statistics_updates': 968640,
        'view_response_reads': 968640, 'unique_method_key_reads': 968640, 'repeated_budget_view_reads': 0,
        'new_recommendations': 576, 'new_independent_confirmation_samples': 0}.items():
        assert summary[name] == expected
    numeric_keys = ('full_grid_entries_checked', 'point_evaluations_checked', 'concave_tangents_checked',
        'independent_portfolios_enumerated', 'first_point_exact_overrides', 'empty_parameter_records',
        'nonconverged_designs', 'missing_finite_lower_designs')
    totals = {name: sum(r['numerical_checks'][name] for r in all_records) for name in numeric_keys}
    saved = sum(x['saved_grid_entries'] for r in all_records for x in r['per_recommendation_numeric_scope'])
    assert totals['full_grid_entries_checked'] == saved
    assert sum(r['raw_check']['raw_response_values_parsed'] for r in all_records) == 600000
    assert len({r['raw_check']['stream_id'] for r in all_records}) == 192
    statistics = summary_check(summary, rows, old, helpers)
    worlds = [read(source/'worlds'/f'world{w}'/'summary.json') for w in range(3)]
    assert summary['world_body_seconds'] == [r['body_seconds'] for r in worlds]
    old.close(summary['observed_execution_span_seconds'], (max(r['finished_timestamp_ns'] for r in worlds)-min(r['started_timestamp_ns'] for r in worlds))/1e9)
    old.close(summary['inference_seconds_sum'], sum(r['inference_seconds_sum'] for r in worlds))
    return {'status': 'passed', 'audit_mode': 'full', 'checked_at_utc': timestamp(),
        'source_directory': source.relative_to(ROOT).as_posix(), 'prepared_ready_sha256': sha(source/'ready.json'),
        'prepared_input_hashes': ready['input_hashes'], 'results_sha256': sha(source/'results.json'),
        'summary_sha256': sha(source/'summary.json'), 'completion_sha256': sha(source/'complete.json'),
        'shard_artifact_hashes': shard_hashes, 'world_audit_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p, _ in reports.values()},
        'replication_audit_hashes': cache_hashes, 'audit_source_sha256': sha(__file__),
        'independent_helper_source_hashes': PURE_DEPENDENCIES, 'raw_response_values_parsed': 600000,
        'saved_standard_normal_values_parsed': 600000, 'unique_world_replication_key_identities': 600000,
        'independent_noise_identities_checked': 192, 'exact_coefficient_intervals_checked': 3456,
        'exact_sse_intervals_checked': 576, 'recommendations_checked': 576, 'full_risk_grid_entries_checked': saved,
        'risk_grid_maximum_if_no_whole_record_abstention': 1800000,
        'numerical_abstention_records': sum(r['numerical_abstention_records'] for r in all_records),
        'numerical_totals': totals, 'statistical_summary_checks': statistics, 'audit_unresolved_count': 0,
        'sampler_calls': 0, 'rng_calls': 0, 'old_response_values_parsed': 0, 'old_statistics_imported': 0,
        'full_phase_raw_numeric_reparses': 0, 'new_performance_optimizers_called': 0,
        'exact_scope': 'Every new binary64 response and each isolated view WLS/SSE, accepted portfolios/HV, events/keys/hashes, six exact tests and Holm; stream evidence rebound in full.',
        'high_precision_scope': 'Every saved LR support point and derivative and every affine-envelope intersection at 90 digits for the statistic midpoint member, plus quantization; not 1.8 million independent optimizers or a second outward proof for whole input intervals.',
        'randomness_scope': 'Saved innovation/response arithmetic checked without PRNG regeneration; distinct stream identifiers do not prove ideal Gaussian independence.',
        'elapsed_seconds_full_binding_phase': time.monotonic()-tick}


def fixture_checks():
    old, helpers = independent_helpers()
    features, scales, _ = old.public_formula()
    keys = (0, 1, 5, 25, 125, 625, 2, 3, 4, 10, 15, 20)
    design = old.public_design(features, scales, keys)
    beta = tuple(map(F, ('-1/2', '1/4', '1/2', '-1/4', '0', '1')))
    values = {k: sum((a*b for a, b in zip(features[k], beta)), F(0)) for k in keys}
    found, sse = exact_view_statistics(values, keys, design['inverse'], features, scales)
    assert found == beta and sse == 0
    # Unused values and their denominators enter neither representation nor fit.
    values[3124] = F(1, 2**1074)
    assert exact_view_statistics(values, keys, design['inverse'], features, scales) == (found, sse)
    values[0] += F(1, 8)
    noisy_beta, noisy_sse = exact_view_statistics(values, keys, design['inverse'], features, scales)
    residuals = {k: values[k]-sum((a*b for a, b in zip(features[k], noisy_beta)), F(0)) for k in keys}
    assert noisy_sse == sum((residuals[k]**2/scales[k]**2 for k in keys), F(0)) > 0
    for j in range(6):
        assert sum((features[k][j]*residuals[k]/scales[k]**2 for k in keys), F(0)) == 0
    assert old.exact_paired_p(0, 0) == 1 and old.exact_paired_p(6, 0) == F(1, 32)
    assert old.holm({'a': F(1, 100), 'b': F(1, 100), 'c': F(1)}) == {'a': F(3, 100), 'b': F(3, 100), 'c': F(1)}
    return {'status': 'passed_selected_pure_fixtures', 'old_response_values_parsed': 0,
        'raw_response_values_parsed': 0, 'sampler_calls': 0, 'rng_calls': 0,
        'synthetic_exact_WLS_cases': 3, 'independent_helper_source_hashes': PURE_DEPENDENCIES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('fixtures', 'prepared', 'stream', 'full'), required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--pre-audit', type=Path)
    parser.add_argument('--world', type=int)
    parser.add_argument('--cache-directory', type=Path)
    parser.add_argument('--world-audits', nargs='*', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    assert args.output.is_relative_to(ROOT)
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.mode == 'fixtures':
        result = fixture_checks()
    else:
        if args.source is None:
            parser.error('--source is required for a formal audit')
        args.source = args.source.resolve()
        if args.mode == 'prepared':
            result = prepared_audit(args.source)
        else:
            if args.pre_audit is None:
                parser.error('--pre-audit is required')
            args.pre_audit = args.pre_audit.resolve()
            if args.mode == 'stream':
                if args.world not in range(3) or args.cache_directory is None:
                    parser.error('--world 0/1/2 and --cache-directory are required')
                result = stream_audit(args.source, args.pre_audit, args.world,
                    args.cache_directory.resolve(), args.output)
            else:
                if args.world_audits is None or len(args.world_audits) != 3:
                    parser.error('--world-audits must provide the three completed world reports')
                result = full_audit(args.source, args.pre_audit, [p.resolve() for p in args.world_audits])
    result.update(checked_at_utc=timestamp(), audit_source_sha256=sha(__file__))
    if args.mode != 'stream':
        save(args.output, result)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
