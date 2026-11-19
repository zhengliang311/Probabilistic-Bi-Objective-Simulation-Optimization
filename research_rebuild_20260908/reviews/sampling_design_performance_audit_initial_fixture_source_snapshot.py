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


def exact_statistics(raw_values, orders, designs, features, scales, budgets=BUDGETS):
    """Two strictly separated prefix views of one decoded new-response map.

    Integer accumulators preserve every binary64 response exactly. The common
    denominator depends on representation only, never on outcomes or truth.
    Each prefix's sums use exactly its own keys; future observations do not
    enter any fitted value. No production sufficient-statistic code is used.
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
    assert exact_paired_p(0, 0) == 1 and exact_paired_p(6, 0) == F(1, 32)
    assert exact_paired_p(3, 3) == 1 and exact_paired_p(2, 7) == F(23, 128)
    adjusted = holm({(0,): F(1, 100), (1,): F(1, 100), (2,): F(1, 5)})
    assert adjusted == {(0,): F(3, 100), (1,): F(3, 100), (2,): F(1, 5)}
    return {'status': 'passed', 'checked_at_utc': timestamp(),
            'audit_source_sha256': sha(__file__), 'exact_statistics_fixtures': 4,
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
