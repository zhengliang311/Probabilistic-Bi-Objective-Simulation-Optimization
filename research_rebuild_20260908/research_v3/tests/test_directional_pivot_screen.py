from fractions import Fraction as F
import mpmath as mp
import pytest

from research_v3.run_directional_pivot_screen import select_criticals, cdf_upper_limit


def test_half_panel_uses_33rd_order_statistic_including_ties():
    rows = [{'world_index': w, 'replication': r, 'critical_interval': [str(r//2),str(r//2)]}
            for w in range(3) for r in range(64)]
    result = select_criticals({'rows': list(reversed(rows))})
    assert all(F(row['critical_exact'])==16 for row in result)
    assert all(row['threshold_upper_values_at_least_critical']==32 for row in result)
    assert all(row['threshold_upper_values_strictly_above_critical']==30 for row in result)
    with pytest.raises(ValueError,match='192 distinct'):
        select_criticals({'rows': rows[:-1]+[rows[0]]})


def test_hoeffding_upper_includes_family_correction_and_rounds_outward():
    record = cdf_upper_limit(122000,131072)
    with mp.workdps(100):
        expected = mp.mpf(122000)/131072+mp.sqrt(mp.log(3000)/(2*131072))
        upper = F(record['cdf_upper_exact'])
        assert mp.mpf(upper.numerator)/upper.denominator >= expected
        assert float(upper)-float(expected)<1e-12
    assert record['excluded_at_joint_95_coverage']
    assert cdf_upper_limit(131072,131072)['cdf_upper_exact']=='1'
    assert not cdf_upper_limit(125000,131072)['excluded_at_joint_95_coverage']
