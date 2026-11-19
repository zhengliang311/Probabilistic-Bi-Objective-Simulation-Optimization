from research_v3.run_hemisphere_calibration import initial_bracket


def test_stochastic_dominance_reuses_only_a_probability_lower_bound():
    old = {'final_upper_exact': '4', 'final_bracket': {
        'lower_exact': '399/100', 'upper_cdf_interval': ['951/1000','952/1000']}}
    preparation = {'initial_bracket': {'lower_exact': '0', 'upper_exact': '6',
        'lower_cdf_interval': ['0','1/2'], 'upper_cdf_interval': ['1521/1600','1']}}
    result = initial_bracket(old, preparation)
    assert result['lower_exact'] == '0' and result['upper_exact'] == '4'
    assert result['upper_cdf_interval'] == ['951/1000','1']
    assert result['lower_cdf_interval'] == ['0','1/2']
    assert preparation['initial_bracket']['upper_exact'] == '6'
