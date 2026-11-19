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
    assert old.exact_paired_p(0, 0) == 1 and old.exact_paired_p(6, 0) == F(1, 32)
    assert old.holm({'a': F(1, 100), 'b': F(1, 100), 'c': F(1)}) == {'a': F(3, 100), 'b': F(3, 100), 'c': F(1)}
    return {'status': 'passed_selected_pure_fixtures', 'old_response_values_parsed': 0,
        'raw_response_values_parsed': 0, 'sampler_calls': 0, 'rng_calls': 0,
        'synthetic_exact_WLS_cases': 2, 'independent_helper_source_hashes': PURE_DEPENDENCIES}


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
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.mode != 'fixtures':
        parser.error('Formal runner schema has not yet been bound; prepared/stream/full are not available in this draft')
    result = fixture_checks()
    result.update(checked_at_utc=timestamp(), audit_source_sha256=sha(__file__))
    save(args.output, result)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
