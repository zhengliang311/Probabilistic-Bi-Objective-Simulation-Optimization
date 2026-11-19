"""Independent, response-free exact audit of the fixed regression design.

This script imports no production module and does not construct a random
generator.  It reads public controls, scales and the saved order only.  Exact
LDL pivots establish rank; floating SVD numbers are diagnostics, not proofs.
"""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import argparse
import hashlib
import json
import math
import time

import numpy as np


ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inverse(matrix):
    n = len(matrix)
    aug = [[F(x) for x in row] + [F(int(i == j)) for j in range(n)]
           for i, row in enumerate(matrix)]
    for k in range(n):
        if not aug[k][k]:
            pivot = next(i for i in range(k + 1, n) if aug[i][k])
            aug[k], aug[pivot] = aug[pivot], aug[k]
        divisor = aug[k][k]
        aug[k] = [x / divisor for x in aug[k]]
        for i in range(n):
            if i != k and aug[i][k]:
                multiplier = aug[i][k]
                aug[i] = [x - multiplier * y for x, y in zip(aug[i], aug[k])]
    result = [row[n:] for row in aug]
    assert all(sum(matrix[i][k] * result[k][j] for k in range(n)) == int(i == j)
               for i in range(n) for j in range(n))
    return result


def ldl_pivots(matrix):
    n = len(matrix)
    lower = [[F(int(i == j)) for j in range(n)] for i in range(n)]
    pivots = []
    for j in range(n):
        pivot = matrix[j][j] - sum(lower[j][k] ** 2 * pivots[k] for k in range(j))
        assert pivot > 0
        pivots.append(pivot)
        for i in range(j + 1, n):
            lower[i][j] = (matrix[i][j] - sum(lower[i][k] * lower[j][k] * pivots[k]
                                            for k in range(j))) / pivot
    assert all(sum(lower[i][k] * pivots[k] * lower[j][k] for k in range(n)) == matrix[i][j]
               for i in range(n) for j in range(n))
    return pivots


def scalar_summary(values):
    floats = np.asarray([float(x) for x in values], dtype=float)
    lo, hi = min(values), max(values)
    return {
        'minimum_exact': str(lo), 'maximum_exact': str(hi),
        'minimum_keys': [i for i, x in enumerate(values) if x == lo],
        'maximum_keys': [i for i, x in enumerate(values) if x == hi],
        'floating_quantiles_probabilities': [0, .25, .5, .75, .95, 1],
        'floating_quantiles': np.quantile(floats, [0, .25, .5, .75, .95, 1]).tolist(),
        'all_exact_values_sha256': hashlib.sha256(
            ''.join(str(x) + '\n' for x in values).encode('ascii')).hexdigest(),
        'exact_value_hash_format': 'one reduced Fraction string per full integer key, newline terminated',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path,
                        default=ROOT / 'reviews/regression_public_design_independent_audit.json')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    started = time.perf_counter()
    source = ROOT / 'outputs/medium_budget_development/protocol.json'
    specification = ROOT / 'reviews/regression_information_protocol.md'
    hashes = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p)
              for p in (source, specification, Path(__file__))}
    saved = json.loads(source.read_text(encoding='utf-8'))
    public = saved['public_problem']
    controls = tuple(product(range(5), repeat=5))
    assert tuple(map(tuple, public['controls'])) == controls
    scales = tuple(F(208 + 4*a - a*a - 8*r - 6*b - 7*d - 4*h, 400)
                   for a, r, b, d, h in controls)
    assert tuple(map(F, public['scales'])) == scales and min(scales) > 0
    order = saved['order']
    assert len(order) == 3125 and sorted(order) == list(range(3125))
    assert all(type(key) is int for key in order)
    assert saved['budgets'] == [60, 240, 960] and saved['seeds'] == list(range(64))
    assert saved['fixed_worlds'] == [['-1/20', '1'], ['1/10', '1'], ['1/5', '1']]
    c = [(4, *row) for row in controls]
    weights = [1 / s ** 2 for s in scales]
    common_w = math.lcm(*(x.denominator for x in weights))
    int_weights = [int(x * common_w) for x in weights]
    rows = []
    for budget in saved['budgets']:
        sampled = order[:budget]
        a = [[sum(int_weights[key] * c[key][i] * c[key][j] for key in sampled)
              for j in range(6)] for i in range(6)]
        gram = [[F(value, 16 * common_w) for value in row] for row in a]
        pivots = ldl_pivots(gram)
        inv = inverse(gram)
        # Every candidate factor equals c' B c / (16 D), using exact integers.
        denominator = math.lcm(*(x.denominator for row in inv for x in row))
        b_matrix = [[int(value * denominator) for value in row] for row in inv]
        factors = [F(sum(row[i] * b_matrix[i][j] * row[j]
                         for i in range(6) for j in range(6)), 16 * denominator) for row in c]
        precision = sum(weights[key] for key in sampled)
        assert gram[0][0] == precision
        p1_factor = 1 / precision
        assert all(value >= p1_factor for value in factors)
        leverages = [value * weight for value, weight in zip(factors, weights)]
        observed = [leverages[key] for key in sampled]
        assert all(0 < value <= 1 for value in observed) and sum(observed) == 6
        whitened = np.asarray([[float(F(value, 4) / scales[key]) for value in c[key]]
                               for key in sampled])
        singular = np.linalg.svd(whitened, compute_uv=False)
        condition = float(singular[0] / singular[-1])
        ratio = [value / p1_factor for value in factors]
        rows.append({
            'budget': budget, 'p6_rank_exact': 6, 'p1_rank_exact': 1,
            'p6_residual_degrees_freedom': budget - 6,
            'p1_residual_degrees_freedom': budget - 1,
            'sampling_keys': sampled, 'precision_exact': str(precision),
            'p1_prediction_variance_factor_exact': str(p1_factor),
            'p6_gram_exact': [[str(x) for x in row] for row in gram],
            'p6_inverse_gram_exact': [[str(x) for x in row] for row in inv],
            'p6_ldl_positive_pivots_exact': list(map(str, pivots)),
            'p6_inverse_times_gram_identity_exact': True,
            'all_prediction_factors_exact_encoding': {
                'integer_matrix_B': [[str(x) for x in row] for row in b_matrix],
                'common_denominator_16D': str(16 * denominator),
                'feature_vector_c': '(4,A,R,B,D,H), integer controls in saved full-key order',
                'formula': "prediction_factor(key) = c(key)' B c(key) / common_denominator_16D",
                'number_of_factors_checked': 3125,
            },
            'p6_prediction_factor': scalar_summary(factors),
            'p6_prediction_to_p1_factor_ratio': scalar_summary(ratio),
            'p6_normalized_leverage_all_candidates': scalar_summary(leverages),
            'observed_hat_leverage_sum_exact': str(sum(observed)),
            'observed_hat_leverage_maximum_exact': str(max(observed)),
            'whitened_design_singular_values_float': singular.tolist(),
            'whitened_design_condition_2_float': condition,
            'gram_condition_2_float_from_squared_design': condition ** 2,
            'conditioning_scope': 'floating diagnostic in prescribed normalized coordinates; exact rank follows positive LDL pivots',
        })
    # A direct witness disproves safety of the sole design without slope features.
    # At b0=-1/5, v=8/5, s=13/25, z_.9>1, even replacing z by 1
    # makes the squared risk contribution exceed b0^2.
    assert F(13, 25) ** 2 * F(8, 5) > F(1, 5) ** 2
    assert all(hashes[name] == sha(ROOT / name) for name in hashes)
    result = {
        'status': 'passed', 'role': 'independent public-design audit before regression response analysis',
        'source_hashes': hashes, 'budgets': rows,
        'controls_checked': 3125, 'scales_independently_reconstructed': 3125,
        'p6_prediction_factors_checked': 9375, 'p6_normalized_leverages_checked': 9375,
        'rank_proof': 'exact positive LDL diagonal with exact reconstruction and inverse identity',
        'p6_zero_prior_safe_designs': 0,
        'prior_proof': 'Any nonzero feature has an unbounded slope; at all-zero controls, b0=-1/5,v=8/5 violates chance feasibility even with Gaussian percentile replaced by the lower value 1.',
        'random_generators_created': 0, 'new_simulator_calls': 0,
        'raw_response_values_read': 0, 'production_modules_imported': [],
        'order_check_scope': 'complete stored permutation validated; no regeneration or order reselection',
        'statistical_scope': 'full rank and numerical conditioning do not establish adequate information, coverage after data-dependent study selection, or decision performance',
        'elapsed_seconds': time.perf_counter() - started,
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'output': str(args.output),
                      'elapsed_seconds': result['elapsed_seconds'],
                      'budgets': [{'N': row['budget'], 'condition': row['whitened_design_condition_2_float'],
                                   'factor_range': row['p6_prediction_factor']['floating_quantiles'][::5],
                                   'ratio_range': row['p6_prediction_to_p1_factor_ratio']['floating_quantiles'][::5]}
                                  for row in rows]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
