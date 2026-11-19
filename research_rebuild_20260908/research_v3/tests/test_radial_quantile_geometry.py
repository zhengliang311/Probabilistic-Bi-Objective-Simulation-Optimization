from fractions import Fraction as F
import pytest
from research_v3.radial_quantile_geometry import k_extrema,Z_PLUS,exact


def test_exact_extrema_keep_all_ties_and_enclose_roots():
    record=k_extrema([1,4,1],[1,2,2])
    assert record['k_min_keys']==[0,1] and record['k_max_keys']==[2]
    assert F(record['k_min_squared_exact'])==Z_PLUS**2
    assert F(record['k_max_squared_exact'])==4*Z_PLUS**2
    for key in ('min','max'):
        left,right=map(F,record[f'k_{key}_interval'])
        assert 0<left<=right and left**2<=F(record[f'k_{key}_squared_exact'])<=right**2


@pytest.mark.parametrize('h,s',[([],[]),([1,2],[1]),([0],[1]),([1],[0]),([-1],[1])])
def test_invalid_public_scale_or_leverage_rejected(h,s):
    with pytest.raises(ValueError): k_extrema(h,s)


def test_float_inputs_not_silently_treated_as_exact():
    with pytest.raises(TypeError):exact(0.5)
