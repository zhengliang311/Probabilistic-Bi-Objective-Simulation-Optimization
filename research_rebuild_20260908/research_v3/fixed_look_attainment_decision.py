"""A fixed-look decision using exact rational statistics and real radicals.

This is the ideal Gaussian sufficient-statistic rule studied by the attainment
integral. Rational inputs are a finite interface; quantized observations are
not thereby identified with latent ideal Gaussian observations. No sampler,
unknown true parameter, or evaluator is accessed.
"""
from __future__ import annotations

from fractions import Fraction as F

from .attainment_distributions import verified_single_look_constants
from .continuous_quality_bounds import _box, _optimal_hv
from .location_scale_reference import _rational


def _sum_of_square_roots_leq(first,second,right):
    """Decide sqrt(first)+sqrt(second)<=right without approximating a root."""
    first,second,right=map(_rational,(first,second,right))
    if first<0 or second<0:
        raise ValueError('Square-root arguments must be nonnegative')
    if right<0:
        return False
    remainder=right*right-first-second
    return remainder>=0 and remainder*remainder>=4*first*second


def _location_upper_less(mean,radicand,bound):
    difference=bound-mean
    return difference>0 and radicand<difference*difference


def _public_inputs(means,standard_deviations,objectives,domain,capacity):
    means=tuple(_rational(value) for value in means)
    scales=tuple(_rational(value) for value in standard_deviations)
    objectives=tuple(tuple(_rational(value) for value in row) for row in objectives)
    domain=_box(domain)
    if not means or len(means)!=len(scales) or len(means)!=len(objectives):
        raise ValueError('Every design requires one offset, positive scale, and objective pair')
    if any(scale<=0 for scale in scales):
        raise ValueError('Relative standard deviations must be positive')
    if any(len(row)!=2 or any(not 0<=value<=1 for value in row) for row in objectives):
        raise ValueError('Two minimization objectives must lie in [0,1]^2 with reference (1,1)')
    if type(capacity) is not int or not 1<=capacity<=3:
        raise ValueError('Capacity must be an exact integer from one to three')
    return means,scales,objectives,domain


def fixed_look_decision(theta_hat,sse,precision,sample_size,means,standard_deviations,objectives,*,domain,capacity=3):
    """Return a JSON-ready fixed-look recommendation and symbolic upper bounds.

    The supplied statistics must be the weighted location estimate, residual
    sum of squares, and sum of known design precisions for the declared order.
    Statistics alone cannot establish that the order was response-independent.
    """
    means,scales,objectives,domain=_public_inputs(means,standard_deviations,objectives,domain,capacity)
    theta_hat,sse,precision=map(_rational,(theta_hat,sse,precision))
    if type(sample_size) is not int or sample_size not in (12,24,32) or sample_size>len(means):
        raise ValueError('Use one predeclared sample size 12,24,32, no greater than the number of designs')
    if sse<0 or precision<=0:
        raise ValueError('Residual sum of squares must be nonnegative and precision strictly positive')
    degrees=sample_size-1
    critical=verified_single_look_constants(degrees)
    student,chi,z_plus=(F(critical[name]) for name in ('student_upper_critical','chi_square_lower_critical','z_plus'))
    if student<=0 or chi<=0 or z_plus<=0:
        raise ArithmeticError('Verified fixed-look critical values must be positive')
    radicand=student*student*sse/(degrees*precision)
    variance_uncapped=sse/chi
    variance_upper=min(domain.variance_high,variance_uncapped)
    theta_cap_applied=not _location_upper_less(theta_hat,radicand,domain.theta_high)
    theta_empty=_location_upper_less(theta_hat,radicand,domain.theta_low)
    variance_empty=variance_upper<domain.variance_low
    empty=theta_empty or variance_empty
    uncapped={'form':'rational_plus_nonnegative_square_root','rational_part':str(theta_hat),'radicand':str(radicand)}
    theta_upper=({'form':'rational','value':str(domain.theta_high)} if theta_cap_applied else dict(uncapped))
    accepted=[]
    if not empty:
        for key,(mean,scale) in enumerate(zip(means,scales)):
            first=F(0) if theta_cap_applied else radicand
            base=domain.theta_high if theta_cap_applied else theta_hat
            second=z_plus*z_plus*scale*scale*variance_upper
            if _sum_of_square_roots_leq(first,second,-mean-base):
                accepted.append(key)
    hv,keys=_optimal_hv(objectives,tuple(accepted),capacity)
    if accepted and not keys:
        # Preserve nonempty attainment when all feasible objectives have zero HV.
        # Selecting one accepted design remains a hypervolume-optimal tie choice.
        keys=(accepted[0],)
    status=('empty_parameter_rectangle_abstention' if empty else
            'fixed_look_feasible_recommendation' if keys else 'no_accepted_design_abstention')
    return {'status':status,'sample_size':sample_size,'degrees_of_freedom':degrees,
        'sufficient_statistics':{'theta_hat':str(theta_hat),'sse':str(sse),'precision':str(precision)},
        'public_domain':domain.as_dict(),'theta_upper_uncapped_symbolic':uncapped,
        'theta_upper_symbolic':theta_upper,'theta_upper_cap_applied':theta_cap_applied,
        'variance_upper_uncapped_exact':str(variance_uncapped),'variance_upper_exact':str(variance_upper),
        'empty_parameter_rectangle':empty,'location_intersection_empty':theta_empty,'variance_intersection_empty':variance_empty,
        'accepted_keys':accepted,'recommendation_keys':list(keys),'exact_hypervolume':str(hv),
        'recommendation':{'keys':list(keys),'candidate_keys':accepted,'exact_hypervolume':str(hv),'status':status},
        'critical_values':critical,'beta':'9/10','one_sided_error_per_parameter':'1/40','fixed_look_joint_error_bound':'1/20',
        'acceptance_arithmetic':'exact_rational_sign_and_square_elimination_of_real_radicals; no_rounded_theta_upper',
        'scope':'ideal_Gaussian_sufficient_statistics_for_one_predeclared_response_independent_unique_design_order_and_sample_size',
        'rational_input_scope':'finite_exact_numeric_interface; rational_or_quantized_responses_are_not_asserted_to_equal_latent_ideal_Gaussian_draws',
        'new_simulator_calls':0}


def from_exact_responses(fixed_order_keys,responses,means,standard_deviations,objectives,*,domain,capacity=3):
    """Compute exact WLS statistics for a supplied predeclared distinct order.

    No observation-interval correction is applied: this implements precisely
    the sufficient-statistic rule, unlike the older quantization-safe baseline.
    """
    means,scales,objectives,domain=_public_inputs(means,standard_deviations,objectives,domain,capacity)
    keys=tuple(fixed_order_keys)
    responses=tuple(_rational(value) for value in responses)
    if len(keys)!=len(responses) or len(keys) not in (12,24,32):
        raise ValueError('One exact response is required for each key at a supported fixed sample size')
    if len(set(keys))!=len(keys) or any(type(key) is not int or not 0<=key<len(means) for key in keys):
        raise ValueError('The fixed order must contain distinct exact integer design keys')
    precision=sum((1/(scales[key]*scales[key]) for key in keys),F(0))
    centered=tuple(response-means[key] for key,response in zip(keys,responses))
    weighted=sum((value/(scales[key]*scales[key]) for key,value in zip(keys,centered)),F(0))
    estimate=weighted/precision
    sse=sum(((value-estimate)**2/(scales[key]*scales[key]) for key,value in zip(keys,centered)),F(0))
    result=fixed_look_decision(estimate,sse,precision,len(keys),means,scales,objectives,domain=domain,capacity=capacity)
    result['fixed_order_keys']=list(keys)
    result['statistics_source']='exact_supplied_responses; no_sampler_called; prior_response_independence_of_order_is_a_caller_assumption'
    return result
