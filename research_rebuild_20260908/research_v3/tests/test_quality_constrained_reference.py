from fractions import Fraction as F

from research_v3.run_quality_constrained_selection import estimated_reference


def test_reference_uses_midpoints_S_degrees_and_physical_quantile():
    public = {'features': [(1, 0, 0, 0, 0, 0), (1, 1, 0, 0, 0, 0)],
              'offsets': [F(0), F(0)], 'scales': [F(1, 2), F(1, 2)],
              'objectives': [(F(0), F(1, 2)), (F(1, 2), F(0))]}
    stats = {'coefficient_estimate_intervals': [['-2', '1'], ['-1/2', '-1/2']] + [['0', '0']] * 4,
             'sse_interval': ['700', '852']}
    result = estimated_reference(public, stats)
    assert result['beta_midpoint_exact'][0] == '-1/2'
    assert result['sse_midpoint_exact'] == '776'
    assert F(result['sigma_interval'][0]) <= 1 <= F(result['sigma_interval'][1])
    assert result['estimated_feasible_count'] == 1
    assert result['estimated_optimal_keys'] == [1] and F(result['h_s_exact']) == F(1, 2)
    assert result['numerically_ambiguous_keys_excluded'] == []
