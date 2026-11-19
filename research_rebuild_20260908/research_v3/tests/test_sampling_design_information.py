from fractions import Fraction as F
from itertools import permutations, product
import hashlib
import json

import pytest

from research_v3.sampling_design_information import (
    PublicInformation, GreedyInformationSequence, diagnose_design,
    compare_designs, integer_adjugate, integer_determinant,
    principal_minor_psd, validate_keys,
)


def determinant_by_permutations(matrix):
    n = len(matrix)
    answer = F(0)
    for permutation in permutations(range(n)):
        inversions = sum(permutation[i] > permutation[j] for i in range(n) for j in range(i + 1, n))
        value = F((-1) ** inversions)
        for i, j in enumerate(permutation):
            value *= matrix[i][j]
        answer += value
    return answer


def independent_inverse(matrix):
    n = len(matrix)
    a = [[F(x) for x in row] + [F(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    for k in range(n):
        pivot = next(i for i in range(k, n) if a[i][k])
        a[k], a[pivot] = a[pivot], a[k]
        divisor = a[k][k]
        a[k] = [x / divisor for x in a[k]]
        for i in range(n):
            if i != k:
                factor = a[i][k]
                a[i] = [x - factor * y for x, y in zip(a[i], a[k])]
    return [row[n:] for row in a]


def direct_information(public, keys):
    return [[sum((public.features[k][i] * public.features[k][j] / public.scales[k]**2
                   for k in keys), F(0)) for j in range(public.rank)] for i in range(public.rank)]


def direct_quadratic(row, covariance):
    return sum((row[i] * covariance[i][j] * row[j]
                for i in range(len(row)) for j in range(len(row))), F(0))


@pytest.mark.parametrize('matrix', [
    [[7]], [[2, 1], [1, 3]], [[4, 1, 2], [1, 5, 1], [2, 1, 7]],
    [[9, 0, 1, 0], [0, 8, 0, 2], [1, 0, 7, 0], [0, 2, 0, 6]],
])
def test_adjugate_independent_rational_inverse_and_determinant(matrix):
    det, adj = integer_adjugate(matrix)
    assert det == determinant_by_permutations(matrix)
    assert [[F(x, det) for x in row] for row in adj] == independent_inverse(matrix)


@pytest.mark.parametrize('matrix', [
    [[0, 1], [1, 0]], [[0, 2, 3], [4, 5, 6], [7, 8, 9]],
    [[1, 2, 3], [2, 4, 6], [1, 0, 1]], [[0, 0], [0, 0]],
    [[-3, 2], [2, 4]], [],
])
def test_bareiss_row_pivot_singular_and_negative(matrix):
    assert integer_determinant(matrix) == determinant_by_permutations(matrix)


def test_full_small_greedy_path_matches_independent_complete_enumeration():
    features = tuple((1, F(a, 2), F(b, 2)) for a, b in product(range(3), repeat=2))
    public = PublicInformation(features, tuple(F(80 + 5 * k, 400) for k in range(9)))
    initial = (0, 2, 6)
    sequence = GreedyInformationSequence(public, initial)
    chosen = list(initial)
    counter = 0
    while len(chosen) < public.design_count:
        matrix = direct_information(public, chosen)
        covariance = independent_inverse(matrix)
        scores = {k: direct_quadratic(public.features[k], covariance) / public.scales[k]**2
                  for k in range(public.design_count) if k not in chosen}
        maximum = max(scores.values())
        ties = sorted(k for k, score in scores.items() if score == maximum)
        runner_up = sorted(scores.values(), reverse=True)[1] if len(scores) > 1 else None
        distinct = sorted(set(scores.values()), reverse=True)
        determinant_before = determinant_by_permutations(matrix)
        record = sequence.step()
        counter += len(scores)
        assert record['selected_key'] == ties[0]
        assert record['winning_tie_keys'] == ties and record['tie_count'] == len(ties)
        assert F(record['winning_score_exact']) == maximum
        assert record['runner_up_score_exact'] == (None if runner_up is None else str(runner_up))
        assert record['second_distinct_score_exact'] == (None if len(distinct) == 1 else str(distinct[1]))
        chosen.append(ties[0])
        determinant_after = determinant_by_permutations(direct_information(public, chosen))
        assert F(record['determinant_ratio_exact']) == determinant_after / determinant_before == 1 + maximum
        assert record['cumulative_candidates_evaluated'] == counter
        assert sequence.keys == tuple(chosen)
        state = sequence.state_record()
        encoded = json.dumps(state['integer_matrix_exact'], sort_keys=True, separators=(',', ':')).encode()
        assert hashlib.sha256(encoded).hexdigest() == record['matrix_after_sha256'] == state['matrix_sha256']
    assert sequence.candidate_scores_evaluated == sum(range(1, 7))
    final = sequence.state_record()
    with pytest.raises(StopIteration):
        sequence.step()
    assert sequence.state_record() == final


def test_exact_ties_choose_smallest_key_and_keep_distinct_runnerup_semantics():
    public = PublicInformation(((1,),) * 5, (1, 1, 1, 2, 3))
    sequence = GreedyInformationSequence(public, (3,))
    record = sequence.step()
    assert record['selected_key'] == 0 and record['winning_tie_keys'] == [0, 1, 2]
    assert record['winning_score_exact'] == record['runner_up_score_exact'] == '4'
    assert record['second_distinct_score_exact'] == '4/9'
    assert sequence.step()['selected_key'] == 1


def test_information_physical_variance_whitening_and_hat_trace_independently():
    public = PublicInformation(tuple((1, F(k, 4)) for k in range(5)), (F(1, 2), 1, F(3, 4), 1, F(5, 4)))
    keys = (0, 2, 4)
    record = diagnose_design(public, keys)
    matrix = direct_information(public, keys)
    covariance = independent_inverse(matrix)
    h = [direct_quadratic(row, covariance) for row in public.features]
    ell = [value / scale**2 for value, scale in zip(h, public.scales)]
    assert record['precision_matrix_exact'] == [[str(v) for v in row] for row in matrix]
    assert record['covariance_factor_exact'] == [[str(v) for v in row] for row in covariance]
    assert record['h_exact'] == list(map(str, h)) and record['ell_exact'] == list(map(str, ell))
    assert F(record['determinant_exact']) == determinant_by_permutations(matrix)
    assert sum(ell[k] for k in keys) == 2 and F(record['hat_trace_exact']) == 2
    assert record['h_statistics']['mean_exact'] == str(sum(h) / 5)
    assert record['variance_multiplier_estimator_squared_cv_exact'] == '2'


def test_unselected_whitened_variance_can_exceed_one():
    public = PublicInformation(((1,), (1,)), (10, F(1, 100)))
    record = diagnose_design(public, (0,))
    assert record['h_exact'] == ['100', '100']
    assert record['ell_exact'] == ['1', '1000000']
    assert record['variance_multiplier_estimator_squared_cv_exact'] is None


def test_all_principal_minors_not_only_leading_minors():
    matrix = [[F(0) for _ in range(6)] for _ in range(6)]
    for k, value in enumerate((0, -1, 1, 1, 1, 1)):
        matrix[k][k] = value
    assert all(determinant_by_permutations([row[:k] for row in matrix[:k]]) == 0 for k in range(1, 7))
    result = principal_minor_psd(matrix)
    assert len(result['principal_minors']) == 63
    assert not result['is_psd']
    assert next(r for r in result['principal_minors'] if r['mask'] == 2)['determinant_exact'] == '-1'


def test_singular_psd_and_indefinite_offdiagonal_cases():
    assert principal_minor_psd(((1, 1), (1, 1)))['is_psd']
    assert principal_minor_psd(((0, 0), (0, 0)))['is_psd']
    assert not principal_minor_psd(((0, 1), (1, 1)))['is_psd']
    for matrix in (((F(1, 3), F(1, 7)), (F(1, 7), F(1, 2))), ((1, 2), (2, 1))):
        result = principal_minor_psd(matrix)
        for row in result['principal_minors']:
            keys = row['indices']
            expected = determinant_by_permutations([[matrix[i][j] for j in keys] for i in keys])
            assert F(row['determinant_exact']) == expected


def test_determinant_and_max_h_improvement_do_not_imply_loewner_dominance():
    public = PublicInformation(tuple((1, F(k, 4)) for k in range(5)), (1,) * 5)
    old, new = [diagnose_design(public, keys) for keys in ((0, 1, 2), (0, 2, 4))]
    result = compare_designs(old, new)
    assert F(result['determinant_new_over_old_exact']) == 4
    assert F(result['h_maximum_new_over_old_exact']) < 1
    assert not result['covariance_difference_psd']
    assert any(F(r['determinant_exact']) < 0 for r in result['principal_minors'])
    expected = [F(b) / F(a) for a, b in zip(old['h_exact'], new['h_exact'])]
    assert result['h_pointwise_new_over_old_exact'] == list(map(str, expected))
    same = compare_designs(old, old)
    assert same['covariance_difference_psd'] and same['h_equal_count'] == 5


@pytest.mark.parametrize('features, scales, error', [
    (((1, 0.5),), (1,), TypeError), (((True,),), (1,), TypeError),
    (((1,),), (1.0,), TypeError), (((1,),), (0,), ValueError),
    (((1,),), (F(1, 401),), ValueError), (((1, F(1, 3)),), (1,), ValueError),
    (((0,),), (1,), ValueError), (((1, 2),), (1,), ValueError),
    (((1,), (1, 0)), (1, 1), ValueError), ((), (), ValueError),
])
def test_invalid_public_values_are_rejected(features, scales, error):
    with pytest.raises(error):
        PublicInformation(features, scales)


def test_key_rank_and_comparison_validation():
    public = PublicInformation(((1, 0), (1, 0), (1, 1)), (1, 1, 1))
    for keys in ((0, 0), (0, 3), (True, 2), (0.0, 2)):
        with pytest.raises(ValueError):
            GreedyInformationSequence(public, keys)
    with pytest.raises(ValueError):
        GreedyInformationSequence(public, (0, 1))
    with pytest.raises(ValueError):
        diagnose_design(public, (0,))
    with pytest.raises(ValueError):
        validate_keys(public, (0, 2), complete=True)
    assert validate_keys(public, (2, 1, 0), complete=True) == (2, 1, 0)
    with pytest.raises(ValueError):
        compare_designs(diagnose_design(public, (0, 2)), diagnose_design(public, (0, 1, 2)))


def test_declared_complete_candidate_count_is_exact():
    assert sum(3125 - t for t in range(6, 960)) == 2520945


def test_prescribed_six_points_and_full_grid_have_analytic_unit_scale_geometry():
    features = tuple((F(1), *(F(v, 4) for v in x)) for x in product(range(5), repeat=5))
    public = PublicInformation(features, (1,) * 3125)
    sequence = GreedyInformationSequence(public)
    assert sequence.keys == (0, 4, 20, 100, 500, 2500)
    assert abs(determinant_by_permutations([features[k] for k in sequence.keys])) == 1
    record = diagnose_design(public, sequence.keys)
    expected = [(1 - sum(row[1:]))**2 + sum(x*x for x in row[1:]) for row in features]
    assert record['h_exact'] == list(map(str, expected))
    assert record['ell_exact'] == record['h_exact']
    assert record['determinant_exact'] == '1'
    assert record['hat_trace_exact'] == '6'
    assert record['h_statistics']['maximum_exact'] == '21'
    assert record['h_statistics']['maximum_keys'] == [3124]
    assert sequence.steps_completed == sequence.candidate_scores_evaluated == 0
