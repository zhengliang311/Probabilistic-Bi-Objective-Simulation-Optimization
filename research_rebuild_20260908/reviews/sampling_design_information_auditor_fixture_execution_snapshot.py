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
    for name, digest in ready['new_source_hashes'].items():
        assert sha(ROOT/name) == digest, name
        assert sha(source/'source_snapshot'/name) == digest, name
    for name, digest in ready['input_hashes'].items():
        assert sha(source/name) == digest, name
    inputs = load(source/'public_inputs.json')
    assert inputs['candidate_keys'] == list(range(3125))
    assert list(map(F, inputs['scales'])) == [F(s,400) for s in scales]
    assert [[F(x) for x in row] for row in inputs['features']] == [[F(x,4) for x in row] for row in vectors]
    assert inputs['old_order_prefix960'] == order
    assert inputs['budgets'] == list(BUDGETS)
    protocol = load(source/'protocol.json')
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
    return {'status':'passed','fixture_groups':6,'raw_response_values_parsed':0,'sampler_calls':0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('fixtures','prepared','full'), required=True)
    parser.add_argument('--source', type=Path, default=ROOT/'outputs/sampling_design_information')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Audit output already exists')
    started = time.monotonic()
    if args.mode == 'fixtures':
        result = fixtures()
    else:
        result, context = check_prepared(args.source.resolve())
        if args.mode == 'full':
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
