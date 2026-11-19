from fractions import Fraction as F

import pytest

from research_v3.model_structure_development_summary import METHODS, RHOS, summarize

MODEL_IDS = [f'g{g}_s{s}' for s in range(3) for g in range(3)]


def outcome(ratio, *, unsafe=False, abstained=False):
    ratio = F(ratio)
    return {'unsafe': unsafe, 'empty': abstained, 'relative_hypervolume_exact': str(ratio),
            'accepted_count': 0 if abstained else 3, 'numerical_abstention': abstained,
            'safe_quality_success': {rho: not unsafe and not abstained and ratio >= F(rho) for rho in RHOS}}


def panel(n=32):
    return [{'model_id': model, 'replication': r, 'status': 'completed',
             METHODS[0]: outcome('1' if r % 2 == 0 else '0', abstained=r % 2 == 1),
             METHODS[1]: outcome('4/5')}
            for model in MODEL_IDS for r in range(n)]


@pytest.mark.parametrize('n', [4, 32])
def test_full_development_panel_counts_exact_paired_moments_and_all_worsening(n):
    result = summarize(reversed(panel(n)), MODEL_IDS, **({} if n == 32 else {'replications': n}))
    assert result['completed_paired_replications'] == 9*n
    assert [cell['model_id'] for cell in result['cells']] == MODEL_IDS
    assert len(result['paired_success_comparisons']) == 36
    assert len(result['primary_comparisons']) == 9
    assert 'primary_tests' not in result
    for cell in result['cells']:
        assert cell[METHODS[0]]['empty']['count'] == n//2
        assert cell[METHODS[0]]['numerical_abstention_count'] == n//2
        assert cell[METHODS[0]]['safe_quality_success']['9/10']['count'] == n//2
        pair = cell['paired_hypervolume']
        assert pair['improved'] == pair['worsened'] == n//2
        assert pair['worsened_replications'] == list(range(1, n, 2))
        assert F(pair['mean_exact']) == -F(3, 10)
        assert F(pair['standard_error_squared_exact']) == F(1, 4*(n-1))
    for primary in result['primary_comparisons']:
        assert primary['rho'] == '9/10'
        assert F(primary['paired_success_difference']['mean_exact']) == F(1, 2)


def test_unsafe_outcomes_stay_in_denominator_and_zero_discordance_has_interval():
    rows = panel(4)
    for row in rows:
        row[METHODS[0]], row[METHODS[1]] = outcome(1, unsafe=True), outcome(0, abstained=True)
    result = summarize(rows, MODEL_IDS, 4)
    assert all(cell[METHODS[0]]['unsafe']['count'] == 4 for cell in result['cells'])
    assert all(cell[METHODS[0]]['safe_quality_success']['9/10']['count'] == 0 for cell in result['cells'])
    for comparison in result['primary_comparisons']:
        lo, hi = comparison['pointwise_95_conservative_paired_difference_interval']
        assert lo < 0 < hi
        assert F(comparison['paired_success_difference']['mean_exact']) == 0


def test_missing_duplicate_failed_or_incomplete_executions_are_not_dropped():
    rows = panel(4)
    for invalid in (rows[:-1], rows[:-1]+[rows[0]]):
        with pytest.raises(ValueError, match='complete paired panel'):
            summarize(invalid, MODEL_IDS, 4)
    for change in ({'failure': {'type': 'ArithmeticError'}}, {'status': 'failed'}, {'status': 'running'}):
        invalid = rows[:-1]+[rows[-1] | change]
        with pytest.raises(ValueError, match='must be preserved'):
            summarize(invalid, MODEL_IDS, 4)
    with pytest.raises(ValueError, match='nine distinct'):
        summarize(rows, MODEL_IDS[:-1]+[MODEL_IDS[0]], 4)
