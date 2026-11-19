"""Fixed-rank tolerance calibration for at most three validation directions."""
from fractions import Fraction as F
from math import ceil
import time

import numpy as np

from .certified_numeric import Interval
from .directional_pivot_numeric import prepare_geometry, pivot_bounds
from .run_directional_tolerance_calibration import select_order_bound

SAMPLES = 131072
VALIDATION_DEGREES = 2337
ERROR = F(1, 9000)
COVERAGE = F(19, 20)
Z_HIGH = F('1.281551565545')


def fixed_parameters():
    """Outward Hoeffding allowance and the prespecified one-based sample rank."""
    content = COVERAGE / (1 - ERROR)
    epsilon = (Interval.point(1 / ERROR).log() / (2 * SAMPLES)).sqrt()
    upper = F(epsilon.hi)
    rank = ceil(SAMPLES * (content + upper))
    if not 1 <= rank <= SAMPLES:
        raise ValueError('The fixed sample size cannot support the required rank')
    return {
        'samples': SAMPLES, 'order_statistic': rank,
        'calibration_error_exact': str(ERROR), 'conditional_content_exact': str(content),
        'hoeffding_error_interval_exact': [str(F(epsilon.lo)), str(upper)],
        'hoeffding_error_upper_exact': str(upper),
        'order_content_lower_exact': str(F(rank, SAMPLES) - upper),
        'marginal_coverage_lower_exact': str(content * (1 - ERROR)),
    }


def calibrate(c_inverse, features, h, scales, seed_entropy):
    """Return a reliable sample-rank enclosure; draw all Q before all Z.

    Arithmetic bounds are conditional on machine draws.  The tolerance claim
    additionally assumes ideal independent chi-square and Gaussian sampling.
    """
    started = time.perf_counter()
    parameters = fixed_parameters()
    geometry = prepare_geometry(c_inverse, features, h, scales, Z_HIGH)
    directions, rank = geometry.d.shape
    if rank != 6 or not 1 <= directions <= 3:
        raise ValueError('Require one to three fixed directions in the rank-six model')
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed_entropy)))
    q = rng.chisquare(VALIDATION_DEGREES, size=SAMPLES)
    z = rng.standard_normal((SAMPLES, 6))
    lower, upper = pivot_bounds(z, q, geometry, degrees=VALIDATION_DEGREES)
    if lower.shape != (SAMPLES,) or upper.shape != (SAMPLES,):
        raise ValueError('The complete fixed number of pivotal enclosures is required')
    selected = select_order_bound(lower, upper, parameters['order_statistic'])
    lo, hi = map(F, selected['sample_order_statistic_interval_exact'])
    if hi <= 0:
        raise ArithmeticError('The selected constant must support a positive validation margin')
    width_upper = float(np.nextafter(np.max(upper-lower), np.inf))
    return parameters | selected | {
        'status': 'completed', 'seed_entropy': list(seed_entropy),
        'degrees': VALIDATION_DEGREES, 'direction_count': directions,
        'z_high_exact': str(Z_HIGH), 'critical_lower_exact': str(lo),
        'critical_interval_width_exact': str(hi-lo),
        'maximum_sample_enclosure_width_upper_exact': str(F(width_upper)),
        'geometry_diagnostics': geometry.diagnostics,
        'counts': {'pivotal_samples': SAMPLES, 'chi_square_variates_drawn': SAMPLES,
                   'gaussian_coordinates_drawn': 6*SAMPLES,
                   'direction_projections_computed': directions*SAMPLES,
                   'raw_response_records_read': 0, 'new_simulation_evaluations': 0,
                   'new_statistical_fits': 0, 'new_recommendations': 0,
                   'seconds': time.perf_counter()-started},
    }


def margin_intervals(scales, h, critical):
    """Enclose z_high*s + c*sqrt(h); critical is the selected exact upper end."""
    scales, h, critical = tuple(map(F, scales)), tuple(map(F, h)), F(critical)
    if len(scales) != len(h) or not scales or min(scales+h) <= 0 or critical <= 0:
        raise ValueError('Require aligned positive scales, prediction variances and critical value')
    return [Interval.point(Z_HIGH*s) + Interval.point(critical)*Interval.point(v).sqrt()
            for s, v in zip(scales, h)]
