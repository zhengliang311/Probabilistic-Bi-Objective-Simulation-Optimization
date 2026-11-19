"""Outward rank-six joint LR calibration for N=960 and N=3125.

The old N=960 calibration is delegated or copied from a caller-authenticated
record. The new odd residual degrees use half-integer Gamma recurrences.
No response, simulator, normal draw, or asymptotic pivot is used here.
"""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import time

from .certified_numeric import Interval, normal_cdf_interval, pi_interval
from . import regression_lr_distribution as legacy

SUPPORTED_SAMPLE_SIZES = (960, 3125)
REGRESSION_RANK = 6
TARGET = F(19, 20)
CRITICAL_TOLERANCE = F(1, 10**5)
CDF_WIDTH_TOLERANCE = F(1, 10**8)
ROOT_BISECTIONS = legacy.ROOT_BISECTIONS
INITIAL_CRITICAL_UPPER = F(64)


def _sample_size(value):
    if type(value) is not int or value not in SUPPORTED_SAMPLE_SIZES:
        raise ValueError('Only rank-six sample sizes 960 and 3125 are supported')
    return value


def _exact(value):
    return legacy._exact(value)


def _serial(value):
    return [str(value.lo), str(value.hi)]


def _probability(value):
    left, right = max(Decimal(0), value.lo), min(Decimal(1), value.hi)
    if left > right:
        raise ArithmeticError('Computed probability enclosure excludes [0,1]')
    return Interval(left, right)


def _odd_chi_square_point(value, degrees):
    """Positive half-integer recurrence; private general odd-df math kernel."""
    value = _exact(value)
    if type(degrees) is not int or degrees < 1 or degrees % 2 != 1:
        raise ValueError('Positive odd residual degrees are required')
    if value < 0:
        raise ValueError('Nonnegative chi-square argument is required')
    if value == 0:
        return Interval.point(0)
    q = Interval.point(value)
    u = q / 2
    k = (degrees - 1) // 2
    base = 2 * normal_cdf_interval(q.sqrt()) - 1
    term = 2 * (u / pi_interval()).sqrt() * (-u).exp()
    correction = Interval.point(0)
    for j in range(k):
        correction = correction + term
        if j + 1 < k:
            term = term * u / F(2*j + 3, 2)
    return _probability(base - correction)


def chi_square_cdf_interval(value, degrees=3119):
    """Enclose the new odd-df CDF; use monotonicity for interval arguments."""
    if type(degrees) is not int or degrees != 3119:
        raise ValueError('This public extension is restricted to 3119 degrees')
    value = value if isinstance(value, Interval) else Interval.point(_exact(value))
    if value.lo < 0:
        raise ValueError('Nonnegative chi-square interval is required')
    left = _odd_chi_square_point(F(value.lo), degrees)
    if value.lo == value.hi:
        return left
    right = _odd_chi_square_point(F(value.hi), degrees)
    return Interval(left.lo, right.hi)


@lru_cache(maxsize=1)
def _correction_coefficient(n):
    """K=exp(-a)*a**m/Gamma(m), a=N/2, m=(N-6)/2 half-integer."""
    if n != 3125:
        raise ValueError('The half-integer correction is specific to N=3125')
    a = F(n, 2)
    k = (n - 7) // 2
    term = Interval.point(-a).exp() * (Interval.point(a) / pi_interval()).sqrt()
    for j in range(k):
        term = term * a / F(2*j + 1, 2)
    return term


@lru_cache(maxsize=256)
def _cdf_details(c, n):
    if c == 0:
        zero = Interval.point(0)
        return zero, None, None, zero, zero
    lower = legacy._root_bracket(c, n, 'lower')
    upper = legacy._root_bracket(c, n, 'upper')
    left = Interval(Interval.point(lower[0]).lo, Interval.point(lower[1]).hi)
    right = Interval(Interval.point(upper[0]).lo, Interval.point(upper[1]).hi)
    mass = chi_square_cdf_interval(n*right) - chi_square_cdf_interval(n*left)
    correction = (Interval.point(-c/2).exp() * _correction_coefficient(n)
                  * (legacy._primitive(right, c, n) - legacy._primitive(left, c, n)))
    return _probability(mass - correction), lower, upper, mass, correction


def joint_cdf_interval(critical, sample_size):
    n = _sample_size(sample_size)
    c = _exact(critical)
    if c < 0:
        raise ValueError('Critical value must be nonnegative')
    if n == 960:
        return legacy.joint_cdf_interval(c, n)
    return _cdf_details(c, n)[0]


def cdf_record(critical, sample_size):
    n = _sample_size(sample_size)
    c = _exact(critical)
    if c < 0:
        raise ValueError('Critical value must be nonnegative')
    if n == 960:
        return legacy.cdf_record(c, n)
    value, lower, upper, mass, correction = _cdf_details(c, n)
    roots = None if lower is None else {
        'normalized_lower_root_bracket': [str(lower[0]), str(lower[1])],
        'normalized_upper_root_bracket': [str(upper[0]), str(upper[1])],
        'lower_root_bisections': lower[2], 'upper_root_bisections': upper[2]}
    return {'sample_size': n, 'regression_rank': 6, 'degrees': n-6,
            'critical_exact': str(c), 'cdf_interval': _serial(value),
            'cdf_width_exact': str(F(value.hi)-F(value.lo)),
            'root_enclosures': roots, 'chi_square_mass_interval': _serial(mass),
            'erlang_correction_interval': _serial(correction),
            'residual_gamma_shape_exact': str(F(n-6, 2)),
            'half_integer_recurrence_terms': (n-7)//2,
            'method': 'finite elementary antiderivative, odd chi-square mass, and half-integer Gamma correction with outward arithmetic'}


def validate_reused_960_record(record):
    """Validate structure, not provenance; caller authenticates old source hash."""
    if (not isinstance(record, dict) or record.get('verified') is not True
            or record.get('sample_size') != 960 or record.get('regression_rank') != 6
            or record.get('degrees') != 954 or F(record['delta']) != F(1, 20)
            or F(record['target']) != TARGET or F(record['fixed_look_total_error']) != F(1, 20)):
        raise ValueError('Require the authenticated old N=960 rank-six calibration')
    left, right = map(F, record['critical_bracket'])
    lower = tuple(map(F, record['cdf_interval_at_lower']))
    upper = tuple(map(F, record['cdf_interval_at_upper']))
    if (not 0 < left < right or (left, right) != (F(record['c_lower']), F(record['c_upper']))
            or right-left > CRITICAL_TOLERANCE
            or not 0 <= lower[0] <= lower[1] <= TARGET <= upper[0] <= upper[1] <= 1
            or upper[1]-upper[0] > CDF_WIDTH_TOLERANCE
            or F(record['critical_tolerance_exact']) != CRITICAL_TOLERANCE
            or F(record['cdf_width_tolerance_exact']) != CDF_WIDTH_TOLERANCE
            or record['root_bisections_per_side'] != ROOT_BISECTIONS):
        raise ValueError('The old calibration endpoints or precision do not match')
    return deepcopy(record)


@lru_cache(maxsize=1)
def _critical_values_cached(n):
    started = time.monotonic()
    left, right = F(0), INITIAL_CRITICAL_UPPER
    trace = []
    cache_before = _cdf_details.cache_info()
    search_requests, endpoint_requests = 0, 0
    arguments = set()
    last_attempt = None

    def progress():
        cache_after = _cdf_details.cache_info()
        return {'sample_size': n, 'critical_bracket': [str(left), str(right)],
                'trace': deepcopy(trace), 'last_attempt': deepcopy(last_attempt),
                'search_cdf_requests': search_requests,
                'endpoint_record_requests': endpoint_requests,
                'total_cdf_requests': search_requests+endpoint_requests,
                'distinct_cdf_arguments': len(arguments),
                'kernel_cache_hits_during_calibration': cache_after.hits-cache_before.hits,
                'kernel_cache_misses_during_calibration': cache_after.misses-cache_before.misses,
                'elapsed_seconds': time.monotonic()-started}

    def fail(message):
        error = ArithmeticError(message)
        error.calibration_progress = progress()
        raise error

    search_requests += 1
    arguments.add(right)
    upper_value = joint_cdf_interval(right, n)
    last_attempt = {'critical_exact': str(right), 'cdf_interval': _serial(upper_value)}
    if F(upper_value.lo) < TARGET:
        fail('Predeclared critical upper bracket failed the .95 CDF check')
    while right-left > CRITICAL_TOLERANCE:
        midpoint = (left+right)/2
        search_requests += 1
        arguments.add(midpoint)
        value = joint_cdf_interval(midpoint, n)
        last_attempt = {'critical_exact': str(midpoint), 'cdf_interval': _serial(value)}
        width = F(value.hi)-F(value.lo)
        if width > CDF_WIDTH_TOLERANCE:
            fail('CDF enclosure did not meet the predeclared width requirement')
        if F(value.lo) >= TARGET:
            action = 'move_upper'; right = midpoint
        elif F(value.hi) <= TARGET:
            action = 'move_lower'; left = midpoint
        else:
            fail('CDF comparison unresolved before critical precision was achieved')
        trace.append({'critical_exact': str(midpoint), 'cdf_interval': _serial(value),
                      'action': action, 'bracket_after': [str(left), str(right)]})
    endpoint_requests += 1
    arguments.add(left)
    lower_record = cdf_record(left, n)
    endpoint_requests += 1
    arguments.add(right)
    upper_record = cdf_record(right, n)
    if (F(lower_record['cdf_interval'][1]) > TARGET
            or F(upper_record['cdf_interval'][0]) < TARGET
            or F(upper_record['cdf_width_exact']) > CDF_WIDTH_TOLERANCE):
        fail('Final reliable critical bracket verification failed')
    counts = progress()
    return {'sample_size': n, 'regression_rank': 6, 'degrees': n-6,
            'c_lower': str(left), 'c_upper': str(right),
            'critical_bracket': [str(left), str(right)],
            'critical_bracket_width_exact': str(right-left),
            'critical_tolerance_exact': str(CRITICAL_TOLERANCE),
            'cdf_interval_at_lower': lower_record['cdf_interval'],
            'cdf_interval_at_upper': upper_record['cdf_interval'],
            'cdf_width_tolerance_exact': str(CDF_WIDTH_TOLERANCE),
            'target': str(TARGET), 'delta': '1/20', 'fixed_look_total_error': '1/20',
            'root_bisections_per_side': ROOT_BISECTIONS,
            'initial_critical_bracket': ['0', str(INITIAL_CRITICAL_UPPER)],
            'critical_bisections': len(trace), 'cdf_evaluations': search_requests, 'trace': trace,
            **{key: counts[key] for key in ('search_cdf_requests', 'endpoint_record_requests',
                'total_cdf_requests', 'distinct_cdf_arguments', 'kernel_cache_hits_during_calibration',
                'kernel_cache_misses_during_calibration')},
            'cdf_evaluations_scope': 'legacy-compatible count of search joint_cdf_interval requests; final endpoint cdf_record requests are reported separately; kernel cache misses count actual new kernel evaluations in this call',
            'lower_cdf_record': lower_record, 'upper_cdf_record': upper_record,
            'elapsed_seconds': time.monotonic()-started, 'verified': True,
            'pivot': 'U + Q - N - N*log(Q/N); independent U~chi2_6 and Q~chi2_(N-6)',
            'scope': 'unrestricted Gaussian likelihood reference; fixed response-independent full-rank design; one prescribed N',
            'residual_gamma_shape_exact': str(F(n-6, 2)),
            'half_integer_recurrence_terms': (n-7)//2,
            'simulation_calls': 0, 'saved_response_records_read': 0}


def critical_values(sample_size, reused_record=None):
    """Calculate new calibration, or validate/deep-copy an old N=960 record."""
    n = _sample_size(sample_size)
    if reused_record is not None:
        if n != 960:
            raise ValueError('Only the already established N=960 record may be reused')
        return validate_reused_960_record(reused_record)
    if n == 960:
        return legacy.critical_values(n)
    return deepcopy(_critical_values_cached(n))


__all__ = ['critical_values', 'joint_cdf_interval', 'cdf_record',
           'chi_square_cdf_interval', 'validate_reused_960_record', 'SUPPORTED_SAMPLE_SIZES']
