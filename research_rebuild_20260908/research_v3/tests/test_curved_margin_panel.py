"""Contract checks on synthetic inputs, separate from the fixed research panel."""
from fractions import Fraction as F
from decimal import Decimal

import mpmath as mp
import pytest

from research_v3.curved_margin_condition import check_curved_margin_condition
from research_v3.curved_margin_geometry import evaluate_curved_margin_geometry
from research_v3.location_scale_reference import ParameterBox
from research_v3.certified_numeric import Interval
from research_v3.run_curved_margin_panel import generate_quantile_record, integration_identity


def synthetic(**changes):
    return dict(means=(F(-4),)*32, standard_deviations=(F(1),)*32,
                objectives=((F(0),F(0)),)*32, source_parameter=(F(0),F(1)),
                domain=ParameterBox(F(-1,5),F(3,10),F(1,2),F(8,5)),
                rho=F(1), kappa=F(1,20), capacity=3) | changes


def boundary_mean():
    with mp.workdps(110):
        return -F(mp.nstr(mp.sqrt(2)*mp.erfinv(mp.mpf('0.9')),110))


@pytest.mark.parametrize('changes', [
    {},
    {'means': (F(-1),)*32},
    {'means': (F(-7,5),)*32},
    {'objectives': ((F(1),F(1)),)*32},
    {'means': (boundary_mean(),)*32},
    {'standard_deviations': (F(1,10),)+(F(1),)*31,
     'objectives': ((F(0),F(0)),(F(1,4),F(1,4)))+((F(1),F(1)),)*30,
     'rho': F(1,2)},
])
def test_geometry_matches_previously_reviewed_wrapper_on_complete_evidence(changes):
    settings=synthetic(**changes)
    new=evaluate_curved_margin_geometry(**settings)
    # r=2 rejects the quantile premise, so this comparison performs no integral.
    old=check_curved_margin_condition(**settings,sampling_keys=tuple(range(32)),r=F(2))
    assert old['integration'] is None
    for key,value in new.items():
        if key != 'integrals_evaluated':
            assert value == old[key], key
    assert new['integrals_evaluated']==0


def test_max_min_witness_differs_from_an_arbitrary_margin_optimum():
    result=evaluate_curved_margin_geometry(**synthetic(
        standard_deviations=(F(1,10),)+(F(1),)*31,
        objectives=((F(0),F(0)),(F(1,4),F(1,4)))+((F(1),F(1)),)*30,
        rho=F(1,2)))
    assert result['margin']['lower_optimizer_keys']==[0]
    assert result['proof_portfolio_keys']==[1]
    assert result['selected_minimum_scale_exact']=='1'
    assert result['selected_scale_threshold_exact']=='1'
    assert [r['minimum_scale_threshold_exact'] for r in result['scale_thresholds']]==['1','1/10']


def test_cached_probabilities_cannot_leak_mutated_serialized_evidence():
    first=evaluate_curved_margin_geometry(**synthetic())
    first['per_design'][0]['source_probability_interval'][0]='0'
    second=evaluate_curved_margin_geometry(**synthetic())
    assert F(second['per_design'][0]['source_probability_interval'][0])>F(9,10)
    assert second['quality_status']=='proven_satisfied'


@pytest.mark.parametrize('changes', [
    {'rho': F(0)}, {'rho': 0.5}, {'kappa': F(0)}, {'kappa': F(1,10)},
    {'capacity': True}, {'source_parameter': (F(1),F(1))},
    {'standard_deviations': (F(0),)+(F(1),)*31},
])
def test_geometry_rejects_invalid_public_contract(changes):
    with pytest.raises((ValueError,TypeError)):
        evaluate_curved_margin_geometry(**synthetic(**changes))


def interval_sequence(values):
    iterator=iter(values)
    calls=[]
    def cdf(argument):
        calls.append(argument)
        lo,hi=next(iterator)
        return Interval(Decimal(lo),Decimal(hi))
    return cdf,calls


def test_quantile_forty_steps_enclose_an_independent_normal_quantile():
    # A synthetic margin outside the five study candidates tests the same rule.
    record=generate_quantile_record(F(1,40))
    assert record['completed_bisections']==40
    assert record['width_below_1e_12_proved']
    assert record['termination_reason']=='completed_40_bisections'
    left,right=map(F,record['final_bracket'])
    assert F(record['r_exact'])==left
    assert right-left==F(record['bracket_width_exact'])<F(1,10**12)
    assert F(record['r_CDF_interval'][1])<=F(37,40)
    with mp.workdps(110):
        true_quantile=mp.sqrt(2)*mp.erfinv(2*mp.mpf(37)/40-1)
        real=lambda x:mp.mpf(x.numerator)/x.denominator
        assert real(left)<true_quantile<real(right)
    for step,row in enumerate(record['trace'],1):
        assert row['step']==step
        assert F(row['midpoint'])==(F(row['left_before'])+F(row['right_before']))/2


def test_unproved_initial_bracket_never_creates_an_ordinate():
    cdf,calls=interval_sequence([('0.92','0.94'),('0.97','0.98')])
    record=generate_quantile_record(F(1,40),cdf=cdf)
    assert len(calls)==2 and not record['initial_bracket_proven']
    assert record['r_exact'] is None and record['r_CDF_interval'] is None
    assert not record['usable_for_positive_event']
    assert record['trace']==[] and record['completed_bisections']==0
    assert record['termination_reason']=='initial_bracket_unproved'


def test_midpoint_overlap_stops_immediately_at_original_proved_left():
    cdf,calls=interval_sequence([('0.90','0.91'),('0.97','0.98'),('0.92','0.94')])
    record=generate_quantile_record(F(1,40),cdf=cdf)
    assert len(calls)==3 and record['completed_bisections']==0
    assert record['trace'][0]['action']=='undetermined_stop'
    assert record['r_exact']==record['initial_bracket'][0]
    assert not record['usable_for_positive_event']
    assert not record['width_below_1e_12_proved']


def test_early_overlap_preserves_a_usable_proved_left_without_false_precision():
    cdf,calls=interval_sequence([('0.90','0.91'),('0.97','0.98'),('0.92','0.925'),('0.92','0.94')])
    record=generate_quantile_record(F(1,40),cdf=cdf)
    assert len(calls)==4 and record['completed_bisections']==1
    assert record['usable_for_positive_event'] and record['r_status']=='proven_satisfied'
    assert [row['action'] for row in record['trace']]==['move_left','undetermined_stop']
    assert F(record['r_exact'])==sum(map(F,record['initial_bracket']))/2
    assert record['r_CDF_interval']==['23/25','37/40']
    assert not record['width_below_1e_12_proved']
    assert F(record['bracket_width_exact'])>F(1,10**12)


@pytest.mark.parametrize('kappa',[0,F(1,10),0.025,True])
def test_quantile_rejects_invalid_or_inexact_margin(kappa):
    with pytest.raises((ValueError,TypeError)):
        generate_quantile_record(kappa)


def identity(**changes):
    settings=dict(sample_size=12,precision=F(20),minimum_scale=F(1),r=F(3,2),
        critical_values={'degrees_of_freedom':11,'student_upper_critical':'2.2009851601',
                         'chi_square_lower_critical':'3.8157482522','z_plus':'1.281551565545'},
        source_hashes={'core':'a','geometry':'b'})
    return integration_identity(**(settings|changes))


def test_identity_uses_exact_inputs_and_every_material_numerical_configuration():
    base=identity()
    assert identity(precision='40/2',r='6/4',source_hashes={'geometry':'b','core':'a'})==base
    for change in ({'precision':F(21)}, {'minimum_scale':F(2)}, {'r':F(8,5)},
                   {'tolerance':F(1,10000)}, {'max_leaves':256},
                   {'source_hashes':{'core':'changed','geometry':'b'}}):
        assert identity(**change)!=base
    critical=dict(degrees_of_freedom=11,student_upper_critical='2.3',
                  chi_square_lower_critical='3.8157482522',z_plus='1.281551565545')
    assert identity(critical_values=critical)!=base


@pytest.mark.parametrize('changes',[{'sample_size':True},{'precision':20.0},
                                  {'minimum_scale':F(0)},{'max_leaves':True}])
def test_identity_rejects_invalid_or_inexact_event(changes):
    with pytest.raises((ValueError,TypeError)):
        identity(**changes)
