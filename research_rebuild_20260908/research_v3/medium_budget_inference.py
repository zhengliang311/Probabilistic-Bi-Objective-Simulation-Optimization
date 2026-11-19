"""Two fixed-sample simultaneous bounds sharing the same WLS observations.

Directed intervals enclose exact statistics of returned binary64 responses.
They do not prove that a finite Gaussian generator samples ideal real normals.
"""
from fractions import Fraction as F
import math

from .certified_numeric import Interval
from .budget_hypervolume import optimal_hypervolume
from .medium_budget_problem import Z_HIGH

METHODS = ('student_chi_square_rectangle', 'endpoint_noncentral_t_band')


def interval_record(value):
    return [str(value.lo), str(value.hi)]


def _minimum(left, right):
    """Enclose min of two real quantities enclosed by the given intervals."""
    return Interval(min(left.lo, right.lo), min(left.hi, right.hi))


def _cdf_record(value):
    lo, hi = map(F, value)
    if not 0 <= lo <= hi <= 1:
        raise ValueError('Invalid stored probability interval')
    return lo, hi


def _check_calibration(problem, calibration, n, precision, method):
    """Check record identity/directions, without recomputing its distributions.

    The calling runner must bind the independently computed calibration and
    its source before responses. These structural checks cannot authenticate
    a fabricated probability record or prove response-independent sampling.
    """
    if type(calibration['sample_size']) is not int or calibration['sample_size'] != n:
        raise ValueError('Use the separately predeclared exact sample size')
    nu = n-1
    if method == METHODS[0]:
        record = calibration['rectangle']
        if (record['verified'] is not True or record['degrees'] != nu
                or record['sample_size'] != n or F(record['one_sided_error']) != F(1,40)
                or F(record['fixed_look_total_error']) != F(1,20)
                or F(record['z_plus']) != Z_HIGH
                or F(record['student_upper']) <= 0 or F(record['chi_square_lower']) <= 0
                or _cdf_record(record['student_cdf_interval'])[0] < F(39,40)
                or _cdf_record(record['chi_square_cdf_interval'])[1] > F(1,40)
                or _cdf_record(record['z_plus_cdf_interval'])[0] < F(9,10)):
            raise ValueError('Rectangle calibration is not verified at the required one-look errors')
    else:
        for name, scale in (('minimum_scale', min(problem.scales)),
                            ('maximum_scale', max(problem.scales))):
            record = calibration['endpoint'][name]
            bounds = _cdf_record((record['cdf_lower'], record['cdf_upper']))
            if (record['verified'] is not True or record['degrees'] != nu
                    or F(record['critical_upper']) <= 0 or F(record['target']) != F(39,40)
                    or bounds[0] < F(39,40)
                    or F(record['noncentrality_squared_exact']) != (Z_HIGH*scale)**2*precision):
                raise ValueError('Endpoint calibration is not verified for this public scale and precision')


class SufficientStatistics:
    def __init__(self, problem):
        self.problem = problem
        self.used = set()
        self.precision = Interval.point(0)
        self.weighted = Interval.point(0)
        self.squares = Interval.point(0)
        self.sse_nonnegative_intersection_applied = False

    def observe(self, key, response):
        if type(key) is not int or not 0 <= key < len(self.problem.controls) or key in self.used:
            raise ValueError('Distinct valid design required')
        if type(response) is not float:
            raise TypeError('Record the returned binary64 response without rounding')
        if not math.isfinite(response):
            raise ValueError('A finite returned binary64 response is required')
        self.used.add(key)
        centered = Interval.point(F.from_float(response))-self.problem.means[key]
        weight = Interval.point(1/(self.problem.scales[key]**2))
        self.precision += weight
        self.weighted += weight*centered
        self.squares += weight*centered.square()

    def snapshot(self):
        if len(self.used) < 2:
            raise ValueError('At least two observations required')
        estimate = self.weighted/self.precision
        sse = self.squares-self.weighted.square()/self.precision
        if sse.hi < 0:
            raise ArithmeticError('SSE enclosure contradicts the nonnegative sum-of-squares identity')
        self.sse_nonnegative_intersection_applied = sse.lo < 0
        if self.sse_nonnegative_intersection_applied:
            # Exact SSE is a sum of weighted squared residuals. Intersecting
            # with its known range preserves coverage even under cancellation.
            sse = Interval(Interval.point(0).lo, sse.hi)
        return estimate, sse


def recommend(problem, stats, calibration, method):
    if stats.problem is not problem:
        raise ValueError('Statistics must belong to this exact public problem object')
    if method not in METHODS or len(stats.used) != calibration['sample_size']:
        raise ValueError('Method and predeclared sample size must match calibration')
    theta, sse = stats.snapshot()
    n, nu = len(stats.used), len(stats.used)-1
    exact_precision = F(calibration['precision_exact'])
    if not F(stats.precision.lo) <= exact_precision <= F(stats.precision.hi):
        raise ArithmeticError('Observed precision differs from predeclared design precision')
    if exact_precision <= 0:
        raise ValueError('Predeclared precision must be strictly positive')
    _check_calibration(problem, calibration, n, exact_precision, method)
    variance_estimate = sse/nu
    standard_error = (variance_estimate/exact_precision).sqrt()
    prior_theta = problem.theta_bounds[1]
    prior_sd = Interval.point(problem.variance_bounds[1]).sqrt()
    unique_scales = sorted(set(problem.scales))
    q_prior = {scale: prior_theta+Z_HIGH*scale*prior_sd for scale in unique_scales}
    empty = False
    diagnostics = {}
    if method == METHODS[0]:
        t = F(calibration['rectangle']['student_upper'])
        c = F(calibration['rectangle']['chi_square_lower'])
        theta_raw = theta+t*standard_error
        variance_raw = sse/c
        theta_upper = min(F(theta_raw.hi), problem.theta_bounds[1])
        variance_upper = min(F(variance_raw.hi), problem.variance_bounds[1])
        empty = theta_upper < problem.theta_bounds[0] or variance_upper < problem.variance_bounds[0]
        raw_sd = variance_raw.sqrt()
        theta_capped = _minimum(theta_raw, Interval.point(problem.theta_bounds[1]))
        variance_capped = _minimum(variance_raw, Interval.point(problem.variance_bounds[1]))
        used_sd = variance_capped.sqrt()
        q_raw = {scale: theta_raw+Z_HIGH*scale*raw_sd for scale in unique_scales}
        q_used = {scale: theta_capped+Z_HIGH*scale*used_sd for scale in unique_scales}
        diagnostics = {'theta_upper_uncapped': interval_record(theta_raw),
                       'variance_upper_uncapped': interval_record(variance_raw),
                       'theta_upper_used': str(theta_upper), 'variance_upper_used': str(variance_upper)}
    else:
        smin, smax = unique_scales[0], unique_scales[-1]
        kmin, kmax = (F(calibration['endpoint'][name]['critical_upper']) for name in ('minimum_scale', 'maximum_scale'))
        low, high = theta+kmin*standard_error, theta+kmax*standard_error
        # Convex combination avoids unnecessary dependence widening of
        # low + lambda*(high-low); the exact affine bound is unchanged.
        q_raw = {scale: (1-(scale-smin)/(smax-smin))*low+(scale-smin)/(smax-smin)*high
                 if smax != smin else low for scale in unique_scales}
        q_used = {scale: _minimum(bound, q_prior[scale]) for scale, bound in q_raw.items()}
        diagnostics = {'minimum_scale_upper_uncapped': interval_record(low),
                       'maximum_scale_upper_uncapped': interval_record(high)}
    accepted, ambiguous = [], 0
    if not empty:
        for key, (mean, scale) in enumerate(zip(problem.means, problem.scales)):
            bound = q_used[scale]
            result = mean+bound
            if result.hi <= 0:
                accepted.append(key)
            elif result.lo <= 0:
                ambiguous += 1
    hv, selected = optimal_hypervolume(problem.objectives, tuple(accepted), problem.capacity)
    if accepted and not selected:
        selected = (accepted[0],)
    return {'method': method, 'budget': n, 'recommended_keys': list(selected),
            'accepted_keys': accepted, 'hypervolume_exact': str(hv),
            'theta_estimate_interval': interval_record(theta), 'sse_interval': interval_record(sse),
            'variance_estimate_interval': interval_record(variance_estimate),
            'precision_exact': str(exact_precision), 'standard_error_interval': interval_record(standard_error),
            'empty_parameter_rectangle': empty, 'ambiguous_numeric_designs_abstained': ambiguous,
            'sse_nonnegative_intersection_applied': stats.sse_nonnegative_intersection_applied,
            'bound_diagnostics': diagnostics,
            'q_bound_table': [{'scale': str(scale), 'raw_upper': str(q_raw[scale].hi),
                              'used_upper': str(q_used[scale].hi),
                              'raw_interval': interval_record(q_raw[scale]),
                              'used_interval': interval_record(q_used[scale])} for scale in unique_scales],
            'risk_scope': 'at_each_separately_predeclared_N; ideal_correct_Gaussian_family; delta=0.05',
            'numerical_scope': 'directed_intervals_of_exact_returned_binary64_responses; finite_rng_not_verified'}
