from fractions import Fraction as F

import pytest

from research_v3.directional_confirmation_summary import METHODS, summarize
from research_v3.full_domain_budget_performance import RHOS


def outcome(ratio, *, unsafe=False, abstained=False):
    ratio = F(ratio)
    return {'unsafe': unsafe, 'empty': abstained, 'relative_hypervolume_exact': str(ratio),
            'accepted_count': 0 if abstained else 3, 'numerical_abstention': abstained,
            'safe_quality_success': {rho: not unsafe and not abstained and ratio >= F(rho) for rho in RHOS}}


def panel(n):
    return [{'world_index': w, 'replication': r,
             METHODS[0]: outcome('1' if r % 2 == 0 else '0', abstained=r % 2 == 1),
             METHODS[1]: outcome('4/5')}
            for w in range(3) for r in range(n)]


@pytest.mark.parametrize('n', [4, 20])
def test_replication_generalization_preserves_abstentions_and_paired_variance(n):
    result = summarize(reversed(panel(n)), n)
    assert result['completed_paired_replications'] == 3 * n
    for cell in result['cells']:
        assert cell[METHODS[0]]['empty']['count'] == n // 2
        assert cell[METHODS[0]]['numerical_abstention_count'] == n // 2
        assert cell[METHODS[0]]['safe_quality_success']['9/10']['count'] == n // 2
        pair = cell['paired_hypervolume']
        assert pair['improved'] == pair['worsened'] == n // 2 and pair['unchanged'] == 0
        assert F(pair['mean_exact']) == -F(3, 10)
        assert F(pair['standard_error_squared_exact']) == F(1, 4 * (n - 1))
        assert pair['worsened_replications'] == list(range(1, n, 2))
    assert len(result['paired_success_comparisons']) == 12
    assert len(result['primary_tests']) == 3
    assert all(x['rho'] == '9/10' for x in result['primary_tests'])
    for row in result['primary_tests']:
        expected_p = F(1, 2 ** (n // 2 - 1))
        assert F(row['mcnemar_p_exact']) == expected_p
        assert F(row['holm']['adjusted_p_exact']) == min(1, 3 * expected_p)


def test_zero_discordance_interval_is_nonzero_and_unsafe_is_retained():
    rows = panel(4)
    for row in rows:
        row[METHODS[0]] = outcome('1', unsafe=True)
        row[METHODS[1]] = outcome('0', abstained=True)
    result = summarize(rows, 4)
    for cell in result['cells']:
        assert cell[METHODS[0]]['unsafe']['count'] == 4
        assert cell[METHODS[0]]['safe_quality_success']['9/10']['count'] == 0
    for pair in result['paired_success_comparisons']:
        lo, hi = pair['pointwise_95_conservative_paired_difference_interval']
        assert lo < 0 < hi
        assert F(pair['paired_success_difference']['mean_exact']) == 0
    assert all(F(x['mcnemar_p_exact']) == 1 and not x['holm']['reject'] for x in result['primary_tests'])


def test_missing_duplicate_and_failed_execution_cannot_be_silently_removed():
    rows = panel(4)
    with pytest.raises(ValueError, match='complete paired panel'):
        summarize(rows[:-1], 4)
    with pytest.raises(ValueError, match='complete paired panel'):
        summarize(rows[:-1] + [rows[0]], 4)
    failed = rows[:-1] + [rows[-1] | {'failure': {'exception': 'ArithmeticError'}}]
    with pytest.raises(ValueError, match='Failed executions must be preserved'):
        summarize(failed, 4)
    assert failed[-1]['failure']['exception'] == 'ArithmeticError'
