from fractions import Fraction as F
from itertools import product

import pytest

from research_v3.medium_budget_problem import make_problem, classify_truth
from research_v3.model_structure_panel import definition, make_public, relative_scale, truth_summary, development_design


@pytest.fixture(scope='module')
def base():
    old=make_problem()
    return {'features':[(1,*(F(x,4) for x in row)) for row in old.controls],
            'scales':old.scales,'objectives':old.objectives,'offsets':[0]*3125,
            'intercept_bounds':['-7/10','-1/5'],'variance_bounds':['1/2','8/5'],'capacity':3}


def test_reference_cell_preserves_original_problem(base):
    panel=definition()
    public=make_public(base,panel['scales'][0])
    assert public.scales==base['scales']
    result=truth_summary(public,panel['gradients'][0]['coefficients_exact'])
    old=classify_truth(make_problem(),F(1,10),F(1))
    for name in ('feasible_keys','possibly_feasible_keys','uncertain_keys','optimum_lower_exact',
                 'optimum_upper_exact','optimizer_keys'):
        assert result[name]==old[name]


def test_full_cross_same_center_and_gradient_magnitudes(base):
    panel=definition()
    assert {(m['gradient_id'],m['scale_id']) for m in panel['models']}==set(product(['g0','g1','g2'],['s0','s1','s2']))
    for gradient in panel['gradients']:
        b=list(map(F,gradient['coefficients_exact']))
        assert b[0]+sum(b[1:])/2==F(-11,20)
        assert sum(map(abs,b[1:]))==F(21,50)
        assert sum(x*x for x in b[1:])==F(19,500)
    scales=[make_public(base,s).scales for s in panel['scales']]
    assert all(s[1562]==F(81,200) and min(s)>0 for s in scales)
    assert len(set(scales))==3  # common nonzero center also excludes proportional shapes


def test_new_scale_shapes_have_distinct_finite_differences():
    panel=definition()
    def s(i,a=F(1,2),r=F(1,2),b=F(1,2),d=F(1,2),h=F(1,2)):
        return relative_scale((1,a,r,b,d,h),panel['scales'][i])
    assert s(0,a=0)-2*s(0)+s(0,a=1)==F(-1,50)
    assert s(1,a=1)-s(1,a=0)==F(1,10)
    assert s(2,r=1,b=1)-s(2,r=1,b=0)-s(2,r=0,b=1)+s(2,r=0,b=0)==F(4,25)


def test_truth_rejects_outside_parameter_family(base):
    public=make_public(base,definition()['scales'][0])
    with pytest.raises(ValueError,match='intercept'):
        truth_summary(public,[-2,0,0,0,0,0])


def test_budget_is_shared_observation_count_and_calibration_is_separate():
    design=development_design(definition())
    assert design['paired_runs']==design['models']*design['replications_per_model']==288
    assert design['planned_new_simulation_evaluations']==288*3125==900000
    assert design['planned_new_recommendations']==2*288
    c=design['planned_calibration']
    assert c['planned_new_public_pivot_samples']==len(c['new_calibrations'])*c['samples_per_structure']==262144
    assert c['reused_public_pivot_samples']==131072
    assert F(c['per_structure_error_exact'])*c['structures']==F(c['total_calibration_error_exact'])
    assert F(c['conditional_content_exact'])*(1-F(c['per_structure_error_exact']))==F(19,20)
    assert design['new_simulation_evaluations_so_far']==0
