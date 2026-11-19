from fractions import Fraction as F

from research_v3.quality_critical_diagnostic import quality_threshold


def test_joint_portfolio_threshold_uses_the_weakest_member():
    objectives = ((F(0),F(4,5)), (F(1,2),F(1,5)), (F(4,5),F(0)))
    thresholds = ((F(49,10),F(51,10)), (F(29,10),F(31,10)), (F(9,10),F(11,10)))
    result = quality_threshold(objectives, thresholds, [0,1,2], F(1,2), capacity=2)
    assert result['critical_interval'] == ['29/10','31/10']
    assert result['witness_safe_keys'] == [0,1]
    assert F(result['witness_hypervolume_exact']) == F(1,2)


def test_unsafe_candidates_are_excluded_and_negative_thresholds_are_not_clipped():
    objectives = ((F(0),F(0)), (F(1,2),F(1,2)))
    result = quality_threshold(objectives, ((F(10),F(10)),(F(-2),F(-1))), [1], F(1,4))
    assert result['critical_interval'] == ['-2','-1']
    assert result['witness_safe_keys'] == [1]
