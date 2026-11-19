from copy import deepcopy
from fractions import Fraction as F

import pytest

from research_v3.run_radial_performance import summarize


def outcome(ratio):
    return {'unsafe': False, 'empty': False, 'relative_hypervolume_exact': str(ratio),
            'accepted_count': 2,
            'safe_quality_success': {rho: ratio >= F(rho) for rho in ('1/2','4/5','9/10','1')}}


def panel():
    return [{'world_index': w, 'replication': r,
             'radial': outcome(F(1) if r < 8 else F(4,5)),
             'joint_likelihood': outcome(F(1) if r == 8 else F(4,5))}
            for w in range(3) for r in range(64)]


def test_paired_improvements_retain_the_adverse_pair_and_three_test_family():
    result = summarize(list(reversed(panel())))
    for cell in result['cells']:
        assert cell['radial']['safe_quality_success_counts']['9/10'] == 8
        assert cell['joint_likelihood']['safe_quality_success_counts']['9/10'] == 1
        assert cell['paired_hypervolume'] == {
            'improved': 8, 'worsened': 1, 'unchanged': 55,
            'mean_difference_exact': '7/320', 'worsened_replications': [8]}
    primary = [x for x in result['paired_success_comparisons'] if x['rho'] == '9/10']
    assert len(primary) == 3
    for row in primary:
        # Two tails of Binomial(9,1/2) at 0 or 1, and a three-world Holm family.
        assert F(row['mcnemar_p_exact']) == F(5,128)
        assert F(row['holm_development_reference']['adjusted_p_exact']) == F(15,128)
        assert not row['holm_development_reference']['reject']


@pytest.mark.parametrize('missing', [True, False])
def test_missing_or_duplicated_replications_cannot_be_reported_as_complete(missing):
    rows = panel()
    if missing:
        rows.pop()
    else:
        rows[-1] = deepcopy(rows[0])
    with pytest.raises(ValueError, match='192 distinct'):
        summarize(rows)
