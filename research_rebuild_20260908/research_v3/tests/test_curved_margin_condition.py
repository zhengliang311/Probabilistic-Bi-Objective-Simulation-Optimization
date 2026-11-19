"""Independent calculus, probability and finite-portfolio checks; no simulations."""
from fractions import Fraction as F
from itertools import combinations

import mpmath as mp
import pytest

from research_v3.curved_margin_condition import curved_probability_bounds, check_curved_margin_condition
from research_v3.location_scale_reference import ParameterBox


CRITICAL = {12: (F('2.2009851601'), F('3.8157482522')),
            24: (F('2.0686576105'), F('11.6885519224')),
            32: (F('2.0395134464'), F('17.5387385814'))}
ZPLUS = F('1.281551565545')


def real(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def phi(value):
    return mp.erfc(-value/mp.sqrt(2))/2


def chi_cdf(q, nu):
    return mp.gammainc(real(nu)/2, 0, q/2, regularized=True)


def inside(value, interval):
    assert real(interval[0]) <= value <= real(interval[1])


def independent_integral(n, T, scale, r, left=None, right=None):
    """Independent mpmath quadrature, without production segment or CDF imports."""
    t, c = map(real, CRITICAL[n]); nu = n-1
    if real(r) <= real(ZPLUS):
        return mp.mpf(0)
    maximum = c*(real(r)/real(ZPLUS))**2
    left = c if left is None else real(left)
    right = maximum if right is None else real(right)
    K = mp.sqrt(real(T))*real(scale)
    D = t/mp.sqrt(nu)
    def f(q):
        lower = -D*mp.sqrt(q)
        upper = lower + K*(real(r)-real(ZPLUS)*mp.sqrt(q/c))
        mass = max(mp.mpf(0), phi(upper)-phi(lower))
        density = q**(real(nu)/2-1)*mp.exp(-q/2)/(2**(real(nu)/2)*mp.gamma(real(nu)/2))
        return mass*density
    # Several independent equal-width pieces resolve the Gaussian transition.
    return mp.quad(f, [left+(right-left)*i/8 for i in range(9)])


def fixture(**changes):
    settings = dict(means=(F(-4),)*32, standard_deviations=(F(1),)*32,
                    objectives=((F(0),F(0)),)*32, source_parameter=(F(0),F(1)),
                    domain=ParameterBox(F(-1,5),F(3,10),F(1,2),F(8,5)),
                    sampling_keys=tuple(range(32)), rho=F(1), kappa=F(1,20),
                    r=F(3,2), eta=None, capacity=3,
                    tolerance=F(1,10000), max_leaves=256)
    return settings | changes


@pytest.mark.parametrize('n', [12,24,32])
def test_full_event_integral_encloses_independent_quadrature(n):
    result = curved_probability_bounds(n,F(n),F(1),F(3,2),tolerance=F(1,10000),max_leaves=256)
    with mp.workdps(90):
        value = independent_integral(n,F(n),F(1),F(3,2))
        inside(value,result['integral_interval'])
        assert 0 < value < 1
    assert result['converged'] and F(result['integral_width_exact']) <= F(1,10000)
    assert result['tail_success_interval'] == ['0','0']
    assert F(result['q_max_exact']) == CRITICAL[n][1]*(F(3,2)/ZPLUS)**2
    assert not any('safe_success_lower' in key for key in result)


def test_saved_leaves_independently_cover_domain_and_enclose_each_integral():
    result = curved_probability_bounds(24,F(24),F(1),F(3,2),tolerance=F(1,10),max_leaves=8)
    leaves = result['final_leaves']
    assert F(leaves[0]['left']) == CRITICAL[24][1]
    assert F(leaves[-1]['right']) == F(result['q_max_exact'])
    assert all(F(a['right']) == F(b['left']) for a,b in zip(leaves,leaves[1:]))
    with mp.workdps(80):
        for row in leaves:
            value = independent_integral(24,F(24),F(1),F(3,2),row['left'],row['right'])
            inside(value,row['integral_interval'])
    assert sum((F(row['integral_interval'][0]) for row in leaves),F(0)) == F(result['integral_interval'][0])


def test_strict_rectangle_improvement_has_an_independent_positive_strip():
    n, T, s, r = 32,F(32),F(1),F(3,2)
    qstar,zstar = F(18),F(-1)
    result = curved_probability_bounds(n,T,s,r,tolerance=F(1,100000),max_leaves=512)
    with mp.workdps(90):
        t,c = map(real,CRITICAL[n]); nu=n-1
        ell=lambda q:-t*mp.sqrt(q/nu)
        upper=lambda q:ell(q)+mp.sqrt(real(T))*real(s)*(real(r)-real(ZPLUS)*mp.sqrt(q/c))
        assert ell(c) < real(zstar) <= upper(real(qstar))
        midpoint=(c+real(qstar))/2
        rectangle=(chi_cdf(real(qstar),nu)-chi_cdf(c,nu))*(phi(real(zstar))-phi(ell(c)))
        strip=(chi_cdf(real(qstar),nu)-chi_cdf(midpoint,nu))*(phi(ell(c))-phi(ell(midpoint)))
        integral=independent_integral(n,T,s,r)
        assert strip > 0 and integral >= rectangle+strip
        assert real(result['integral_interval'][0]) > rectangle


@pytest.mark.parametrize('r',[ZPLUS,F(1),F(0),F(-3)])
def test_empty_event_never_uses_a_negative_r_squared_to_create_mass(r):
    result=curved_probability_bounds(32,F(32),F(1),r)
    assert result['empty_event'] and result['integral_interval']==['0','0']
    assert result['tail_success_interval']==['0','0']
    assert result['converged'] and result['leaves']==0


def test_finite_cutoff_tail_is_counted_only_above_256_and_nonconvergence_is_honest():
    result=curved_probability_bounds(32,F(32),F(1),F(5),tolerance=F(1,10**12),max_leaves=4)
    assert F(result['q_max_exact']) > 256
    assert F(result['finite_integration_upper_exact'])==256
    assert result['tail_success_interval'][0]=='0' and F(result['tail_success_interval'][1])>0
    assert not result['converged'] and result['leaves']==4
    with mp.workdps(90):
        inside(independent_integral(32,F(32),F(1),F(5)),result['integral_interval'])
        tail=1-chi_cdf(mp.mpf(256),31)
        assert tail <= real(result['tail_success_interval'][1])


def test_valid_geometry_and_r_publish_only_the_proved_success_lower():
    result=check_curved_margin_condition(**fixture())
    assert result['quality_status']==result['r_status']=='proven_satisfied'
    assert result['eta_status']=='not_specified' and result['application_requirement_proven'] is None
    assert result['integration']['converged']
    assert F(result['safe_success_lower_exact'])==F(result['integration']['integral_interval'][0])>0
    assert F(result['selected_minimum_scale_exact'])==1
    assert not result['sampling_assumptions_checked']
    absent=check_curved_margin_condition(**fixture(r=F(2),max_leaves=1))
    assert absent['r_status']=='proven_not_satisfied'
    assert absent['integration'] is None and absent['safe_success_lower_exact']=='0'


def hv(points,keys):
    value=F(0)
    for count in range(1,len(keys)+1):
        for part in combinations(keys,count):
            value+=(-1)**(count+1)*(1-max(points[k][0] for k in part))*(1-max(points[k][1] for k in part))
    return value


def test_all_portfolios_confirm_largest_scale_witness_is_not_margin_hv_representative():
    settings=fixture(standard_deviations=(F(1,10),)+(F(1),)*31,
                     objectives=((F(0),F(0)),(F(1,4),F(1,4)))+((F(1),F(1)),)*30,
                     rho=F(1,2),max_leaves=1)
    result=check_curved_margin_condition(**settings)
    assert result['margin']['lower_optimizer_keys']==[0]
    assert result['proof_portfolio_keys']==[1]
    candidates=[part for k in (1,2,3) for part in combinations(range(32),k)
                if hv(settings['objectives'],part)>=F(1,2)]
    best=max(min(settings['standard_deviations'][i] for i in part) for part in candidates)
    assert best==F(result['selected_minimum_scale_exact'])==1
    for row in result['scale_thresholds']:
        for group,bound in [('proven_keys','H_L_exact'),('possible_keys','H_U_exact')]:
            keys=row[group]
            optimum=max([F(0)]+[hv(settings['objectives'],p) for k in (1,2,3) for p in combinations(keys,k)])
            assert optimum==F(row[bound])


@pytest.mark.parametrize('changes',[
    {'objectives':((F(1),F(1)),)*32}, {'means':(F(4),)*32}])
def test_zero_reference_cannot_become_a_positive_relative_quality_guarantee(changes):
    result=check_curved_margin_condition(**fixture(**changes,eta=0,max_leaves=1))
    assert result['quality_status']=='relative_reference_undefined'
    assert result['safe_success_lower_exact']=='0' and result['integration'] is None
    assert not result['application_requirement_proven']


def test_r_cdf_boundary_remains_unresolved_without_false_release():
    with mp.workdps(110):
        kappa=F(mp.nstr(phi(real(F(3,2)))-real(F(9,10)),100))
    result=check_curved_margin_condition(**fixture(kappa=kappa,max_leaves=1))
    assert result['quality_status']=='proven_satisfied' and result['r_status']=='undetermined'
    assert result['integration'] is None and result['safe_success_lower_exact']=='0'


def test_margin_cdf_boundary_keeps_possible_geometry_without_false_release():
    with mp.workdps(110):
        z=mp.sqrt(2)*mp.erfinv(2*real(F(19,20))-1)
        mean=-F(mp.nstr(z,100))
    result=check_curved_margin_condition(**fixture(means=(mean,)*32,max_leaves=1))
    assert result['quality_status']=='undetermined'
    assert result['safe_success_lower_exact']=='0' and result['integration'] is None
    assert F(result['margin']['H_L_exact'])==0 and F(result['margin']['H_U_exact'])==1


def test_event_failure_and_accuracy_failure_are_not_actual_algorithm_failure():
    result=check_curved_margin_condition(**fixture(eta=F(99,100)))
    assert result['event_eta_status']=='proven_not_satisfied'
    assert result['eta_status']=='undetermined' and not result['application_requirement_proven']
    limited=check_curved_margin_condition(**fixture(tolerance=F(1,10**20),max_leaves=1))
    assert not limited['integration']['converged']
    assert F(limited['safe_success_lower_exact'])==F(limited['integration']['integral_interval'][0])


def test_precision_and_minimum_scale_have_the_proved_joint_dependence():
    values=[]
    for T,scale in [(F(4),F(1)),(F(16),F(1)),(F(4),F(2))]:
        result=curved_probability_bounds(12,T,scale,F(3,2),tolerance=F(1,100000),max_leaves=256)
        with mp.workdps(80):
            value=independent_integral(12,T,scale,F(3,2))
            inside(value,result['integral_interval'])
            values.append(value)
    assert values[1]>values[0] and values[1]==values[2]


def test_no_margin_quality_witness_is_distinguished_from_zero_reference():
    result=check_curved_margin_condition(**fixture(means=(F(-7,5),)*32,max_leaves=1))
    assert F(result['base']['H_L_exact'])==1
    assert F(result['margin']['H_U_exact'])==0
    assert result['quality_status']=='proven_not_satisfied'
    assert result['integration'] is None and result['safe_success_lower_exact']=='0'


@pytest.mark.parametrize('args',[
    (True,32,1,F(3,2)),(11,32,1,F(3,2)),(32,0,1,F(3,2)),
    (32,32,0,F(3,2)),(32,32,-1,F(3,2)),(32,32,1,1.5)])
def test_invalid_event_inputs_are_rejected(args):
    with pytest.raises((TypeError,ValueError)):
        curved_probability_bounds(*args)


@pytest.mark.parametrize('changes',[
    {'rho':0},{'kappa':0},{'kappa':F(1,10)},{'r':1.5},
    {'sampling_keys':(0,)*32},{'sampling_keys':tuple(range(11))},
    {'source_parameter':(0,2)},{'max_leaves':0},{'max_leaves':True},{'tolerance':0}])
def test_invalid_condition_inputs_are_rejected(changes):
    with pytest.raises((TypeError,ValueError)):
        check_curved_margin_condition(**fixture(**changes))
