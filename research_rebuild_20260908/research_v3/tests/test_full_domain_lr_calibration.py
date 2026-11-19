"""Fixed-argument mathematics only; never calculate the new study critical."""
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3 import full_domain_lr_calibration as cal
from research_v3 import regression_lr_distribution as old


def number(x):
    x = F(x)
    return mp.mpf(x.numerator)/x.denominator


def contained(interval, value):
    assert number(interval.lo) <= value <= number(interval.hi)


@pytest.mark.parametrize('degrees,q', [(1, F(1,4)), (1, F(3)), (3, F(1)),
                                      (3, F(6)), (11, F(11)),
                                      (3119, F(3000)), (3119, F(3119)), (3119, F(3300))])
def test_half_integer_cdf_against_independent_incomplete_gamma(degrees, q):
    value = cal._odd_chi_square_point(q, degrees)
    with mp.workdps(120):
        expected = mp.gammainc(mp.mpf(degrees)/2, 0, number(q)/2, regularized=True)
        contained(value, expected)
    assert F(value.hi)-F(value.lo) < F(1,10**40)


def test_new_cdf_interval_endpoints_and_zero():
    value = cal.chi_square_cdf_interval(Interval(Decimal(3000), Decimal(3300)))
    assert value.lo == cal.chi_square_cdf_interval(3000).lo
    assert value.hi == cal.chi_square_cdf_interval(3300).hi
    assert cal.chi_square_cdf_interval(0) == Interval.point(0)
    assert cal.joint_cdf_interval(0,3125) == Interval.point(0)
    assert cal.cdf_record(0,3125)['root_enclosures'] is None


@pytest.mark.parametrize('argument,degrees', [(-1,3119), (1,0), (1,2), (1,True)])
def test_odd_kernel_rejects_invalid_domain(argument,degrees):
    with pytest.raises((ValueError,TypeError)):
        cal._odd_chi_square_point(argument,degrees)


@pytest.mark.parametrize('argument,degrees', [(1.0,3119), (True,3119), (1,954)])
def test_public_odd_extension_does_not_silently_reinterpret_inputs(argument,degrees):
    with pytest.raises((ValueError,TypeError)):
        cal.chi_square_cdf_interval(argument,degrees)


def test_half_integer_coefficient_matches_loggamma_not_floor_shape():
    value = cal._correction_coefficient(3125)
    with mp.workdps(120):
        a=mp.mpf(3125)/2; m=mp.mpf(3119)/2
        expected=mp.exp(-a+m*mp.log(a)-mp.loggamma(m))
        contained(value,expected)
        wrong=mp.exp(-a+mp.floor(m)*mp.log(a)-mp.loggamma(mp.floor(m)))
        assert not number(value.lo) <= wrong <= number(value.hi)


def direct_convolution(c,n):
    """Independent numerical reference, never used for a claimed bound."""
    c=number(c); n=mp.mpf(n); shape=(n-6)/2
    constant=-mp.exp(-1-c/n)
    left=-n*mp.lambertw(constant,0).real
    right=-n*mp.lambertw(constant,-1).real
    def integrand(q):
        h=max(mp.mpf(0),c-q+n+n*mp.log(q/n))
        conditional=mp.gammainc(3,0,h/2,regularized=True)
        density=mp.exp((shape-1)*mp.log(q)-q/2-shape*mp.log(2)-mp.loggamma(shape))
        return conditional*density
    return mp.quad(integrand,[left,n,right])


@pytest.mark.parametrize('critical',[F(8),F(16),F(32)])
def test_fixed_lr_cdf_encloses_direct_independent_convolution(critical):
    record=cal.cdf_record(critical,3125)
    value=Interval(*map(Decimal,record['cdf_interval']))
    with mp.workdps(110):
        contained(value,direct_convolution(critical,3125))
    assert F(record['cdf_width_exact']) < cal.CDF_WIDTH_TOLERANCE
    assert record['residual_gamma_shape_exact']=='3119/2'
    assert record['half_integer_recurrence_terms']==1559
    assert record['root_enclosures']['lower_root_bisections']==88
    assert record['root_enclosures']['upper_root_bisections']==88


def test_existing_960_cdf_delegates_without_any_changed_arithmetic():
    assert cal.cdf_record(16,960)==old.cdf_record(16,960)
    assert cal.joint_cdf_interval(16,960)==old.joint_cdf_interval(16,960)


def synthetic_saved_record():
    """Only a structural fixture; not a calibrated study record."""
    return {'verified':True,'sample_size':960,'regression_rank':6,'degrees':954,
            'delta':'1/20','target':'19/20','fixed_look_total_error':'1/20',
            'critical_bracket':['15','15000001/1000000'],
            'c_lower':'15','c_upper':'15000001/1000000',
            'cdf_interval_at_lower':['0.94','0.94'],'cdf_interval_at_upper':['0.96','0.96'],
            'critical_tolerance_exact':'1/100000','cdf_width_tolerance_exact':'1/100000000',
            'root_bisections_per_side':88,'trace':[{'nested':[1,2]}]}


def test_reused_record_is_validated_deepcopied_without_recalculation(monkeypatch):
    def forbidden(*args,**kwargs): raise AssertionError('No recomputation permitted')
    monkeypatch.setattr(old,'critical_values',forbidden)
    record=synthetic_saved_record()
    result=cal.critical_values(960,reused_record=record)
    assert result==record and result is not record
    result['trace'][0]['nested'].append(3)
    assert record['trace'][0]['nested']==[1,2]
    with pytest.raises(ValueError): cal.critical_values(3125,reused_record=record)


@pytest.mark.parametrize('field,value',[
    ('sample_size',3125),('degrees',953),('verified',False),('delta','1/10'),
    ('cdf_interval_at_upper',['.949','.95']),('critical_bracket',['15','16']),
    ('cdf_width_tolerance_exact','1/1000'),('root_bisections_per_side',87)])
def test_corrupted_reuse_record_rejected(field,value):
    record=synthetic_saved_record();record[field]=value
    with pytest.raises((ValueError,TypeError)):
        cal.validate_reused_960_record(record)


@pytest.mark.parametrize('n',[60,240,3124,3126,3125.0,True])
def test_unsupported_samples_rejected(n):
    with pytest.raises(ValueError): cal.joint_cdf_interval(1,n)


def test_unresolved_cdf_comparison_aborts_instead_of_moving_endpoint(monkeypatch):
    # Exercise only the control logic with a fake CDF; no real 3125 search.
    cal._critical_values_cached.cache_clear()
    def synthetic(c,n):
        return Interval(Decimal('.99'),Decimal('1')) if c==64 else Interval(Decimal('.94'),Decimal('.96'))
    monkeypatch.setattr(cal,'joint_cdf_interval',synthetic)
    # Width is deliberately within the fake required tolerance to reach the
    # unresolved comparison branch, without changing production constants.
    monkeypatch.setattr(cal,'CDF_WIDTH_TOLERANCE',F(1,10))
    with pytest.raises(ArithmeticError,match='unresolved') as failure:
        cal._critical_values_cached(3125)
    progress=failure.value.calibration_progress
    assert progress['search_cdf_requests']==progress['total_cdf_requests']==2
    assert progress['endpoint_record_requests']==0 and progress['trace']==[]
    assert progress['last_attempt']['critical_exact']=='32'
    assert progress['critical_bracket']==['0','64']
    cal._critical_values_cached.cache_clear()


def test_search_control_reports_endpoint_requests_separately_and_no_fake_cache_leaks(monkeypatch):
    # This synthetic linear CDF tests accounting and bisection only. It never
    # calls an LR CDF and its successful record is immediately evicted.
    cal._critical_values_cached.cache_clear()
    def synthetic(c,n):return Interval.point(c/64)
    def record(c,n):
        value=synthetic(c,n)
        return {'cdf_interval':[str(value.lo),str(value.hi)],
                'cdf_width_exact':str(F(value.hi)-F(value.lo))}
    monkeypatch.setattr(cal,'joint_cdf_interval',synthetic)
    monkeypatch.setattr(cal,'cdf_record',record)
    try:
        result=cal._critical_values_cached(3125)
        assert result['cdf_evaluations']==result['search_cdf_requests']==result['critical_bisections']+1
        assert result['endpoint_record_requests']==2
        assert result['total_cdf_requests']==result['search_cdf_requests']+2
        assert result['kernel_cache_misses_during_calibration']==0
        assert result['kernel_cache_hits_during_calibration']==0
        assert result['distinct_cdf_arguments']==result['search_cdf_requests']
        assert F(result['c_lower'])<=F(304,5)<=F(result['c_upper'])
    finally:
        cal._critical_values_cached.cache_clear()


def test_directed_arithmetic_independent_of_process_decimal_context():
    reference=cal._odd_chi_square_point(F(3119),3119)
    with localcontext() as ctx:
        ctx.prec=9
        assert cal._odd_chi_square_point(F(3119),3119)==reference
