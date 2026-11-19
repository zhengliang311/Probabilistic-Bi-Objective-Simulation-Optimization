"""Physical risk bounds over the same fixed-design Gaussian joint LR region.

The caller supplies its calibrated LR critical value.  This pure numerical
kernel neither calibrates that value nor asserts a quality-release probability.
Variance cells cover the full public range; reflected coefficient support gives
physical lower bounds, not numerical lower enclosures of the upper risk support.
"""
from __future__ import annotations

from fractions import Fraction as F

from .certified_numeric import Interval as I
from .medium_budget_problem import Z_LOW, Z_HIGH
from .regression_information import RegressionPublicProblem, PreparedDesign, _exact, _slab_support
from .regression_lr_information import _distance_range, _radius_upper


def risk_enclosures(public, snapshot, design, critical, *, variance_bins=32, keys=None):
    """Enclose the risk infimum/supremum on the given nonempty LR region.

    Bounds are returned only for the requested keys (all keys if omitted).
    All arithmetic covers every coefficient/SSE value in the input intervals.
    A proved empty region or unresolved positive SSE returns no risk rows.
    """
    critical = _exact(critical)
    if (not isinstance(public, RegressionPublicProblem) or public.rank != 6
            or not isinstance(design, PreparedDesign) or design.public is not public
            or design.sample_size <= 6 or critical <= 0
            or type(variance_bins) is not int or variance_bins < 1):
        raise ValueError('Require a matching fixed full-rank design, positive LR critical and bin count')
    estimates, sse = tuple(snapshot['coefficient_intervals']), snapshot['sse']
    if len(estimates) != 6 or not all(isinstance(x, I) for x in (*estimates, sse)) or sse.lo < 0:
        raise ValueError('Require outward coefficient and nonnegative SSE intervals')
    requested = tuple(range(len(public.features))) if keys is None else tuple(keys)
    if (len(set(requested)) != len(requested)
            or any(type(k) is not int or not 0 <= k < len(public.features) for k in requested)):
        raise ValueError('Risk keys must be distinct valid design indices')
    result = {'sample_size': design.sample_size, 'degrees': design.degrees,
              'critical_exact': str(critical), 'evaluated_keys': list(requested),
              'variance_bins': variance_bins, 'variance_cells': [], 'rows': [],
              'retained_variance_bins': 0, 'excluded_variance_bins': 0,
              'empty_parameter_intersection': False, 'numerical_abstention': False,
              'radius_evaluations': 0, 'support_evaluations': 0,
              'z_lower_exact': str(Z_LOW), 'z_upper_exact': str(Z_HIGH),
              'scope': 'Physical risk extrema enclosures for the supplied joint LR region and requested keys; caller establishes calibration.'}
    if sse.lo <= 0:
        return result | {'status': 'sse_interval_not_strictly_positive', 'numerical_abstention': True}
    left, right = public.variance_bounds
    minimum_distance, _ = _distance_range(estimates[0], public.intercept_bounds)
    required_radius = minimum_distance**2 / design.inverse_precision[0][0]
    retained = []
    for i in range(variance_bins):
        a = left + (right-left) * F(i, variance_bins)
        b = left + (right-left) * F(i+1, variance_bins)
        radius = _radius_upper(sse, critical, design.sample_size, (a, b))
        excluded = radius < required_radius
        result['variance_cells'].append({'left_exact': str(a), 'right_exact': str(b),
            'radius_upper_exact': str(radius), 'excluded': excluded})
        if not excluded:
            retained.append((I.point(radius), I.point(a).sqrt(), I.point(b).sqrt()))
    result['radius_evaluations'] = variance_bins
    result['retained_variance_bins'] = len(retained)
    result['excluded_variance_bins'] = variance_bins-len(retained)
    if not retained:
        return result | {'status': 'parameter_intersection_proved_empty', 'empty_parameter_intersection': True}
    reflected = tuple(-value for value in estimates)
    reflected_bounds = (-public.intercept_bounds[1], -public.intercept_bounds[0])
    for key in requested:
        phi, geometry = public.features[key], design.geometry[key]
        scale, offset = public.scales[key], public.offsets[key]
        lower, upper = None, None
        for radius, root_left, root_right in retained:
            negative_support, _ = _slab_support(phi, geometry, design.inverse_precision,
                                                reflected, radius, reflected_bounds)
            positive_support, _ = _slab_support(phi, geometry, design.inverse_precision,
                                                estimates, radius, public.intercept_bounds)
            low = F((offset-negative_support+Z_LOW*scale*root_left).lo)
            high = F((offset+positive_support+Z_HIGH*scale*root_right).hi)
            lower = low if lower is None else min(lower, low)
            upper = high if upper is None else max(upper, high)
            result['support_evaluations'] += 2
        result['rows'].append({'key': key, 'risk_lower_exact': str(lower), 'risk_upper_exact': str(upper)})
    return result | {'status': 'complete_risk_enclosures'}
