"""Public directional geometry and outward bounds for machine-drawn pivot samples.

For C = L L.T use d_x = L.T phi_x / sqrt(h_x).  The returned score bounds
enclose max_x[-d_x.Z + k_x(1-R) - c R], R=sqrt(Q/degrees), conditional on
the supplied binary64 Z and Q. They do not bound random-generator distribution
error. Binary64 arithmetic, correctly rounded sqrt, and the usual dot-product
error model (including fused multiply-add) are assumed.
"""
from dataclasses import dataclass
from fractions import Fraction as F

import numpy as np

from .certified_numeric import Interval as I


def _exact(value):
    if isinstance(value, F) or type(value) in (int, str):
        return F(value)
    raise TypeError('Public geometry and critical values must be exact rationals')


def _float_up(value):
    result = float(value)
    return float(np.nextafter(result, np.inf)) if F(result) < value else result


def _float_down(value):
    result = float(value)
    return float(np.nextafter(result, -np.inf)) if F(result) > value else result


def _approx(interval):
    value = 0.0 if interval.lo <= 0 <= interval.hi else float((F(interval.lo)+F(interval.hi))/2)
    error = max(abs(F(value)-F(interval.lo)), abs(F(value)-F(interval.hi)))
    return value, error, F(interval.hi)-F(interval.lo)


@dataclass
class PreparedGeometry:
    d: np.ndarray
    k: np.ndarray
    delta_d: float
    delta_k: float
    diagnostics: dict


def prepare_geometry(c_inverse, features, h, scales, z_plus):
    """Convert already established exact public geometry; do not reconstruct M."""
    c = [[_exact(v) for v in row] for row in c_inverse]
    features = [[_exact(v) for v in row] for row in features]
    h, scales, z_plus = list(map(_exact, h)), list(map(_exact, scales)), _exact(z_plus)
    p, n = len(c), len(features)
    if (p < 1 or any(len(row) != p for row in c+features) or len(h) != n or
            len(scales) != n or not n or min(h+scales+[z_plus]) <= 0):
        raise ValueError('Require aligned positive public geometry')
    if any(c[i][j] != c[j][i] for i in range(p) for j in range(p)):
        raise ValueError('C must be symmetric')
    lower = [[I.point(0) for _ in range(p)] for _ in range(p)]
    root_lowers = []
    for i in range(p):
        for j in range(i+1):
            residual = I.point(c[i][j])-sum((lower[i][v]*lower[j][v] for v in range(j)), I.point(0))
            if i == j:
                if residual.lo <= 0:
                    raise ArithmeticError('Cholesky diagonal is not proved positive')
                lower[i][j] = residual.sqrt()
                root_lowers.append(F(lower[i][j].lo))
            else:
                lower[i][j] = residual/lower[j][j]
    d, k = np.empty((n, p)), np.empty(n)
    errors_d, errors_k, widths = [], [], []
    for x, phi in enumerate(features):
        root_h = I.point(h[x]).sqrt()
        for j in range(p):
            direction = sum((lower[i][j]*phi[i] for i in range(j, p)), I.point(0))/root_h
            d[x, j], error, width = _approx(direction)
            errors_d.append(error)
            widths.append(width)
        k[x], error, width = _approx(z_plus*I.point(scales[x])/root_h)
        errors_k.append(error)
        widths.append(width)
    error_d, error_k = max(errors_d), max(errors_k)
    return PreparedGeometry(d, k, _float_up(error_d), _float_up(error_k), dict(
        rank=p, candidate_count=n, delta_d_exact_upper=str(error_d),
        delta_k_exact_upper=str(error_k), maximum_interval_width_exact=str(max(widths)),
        minimum_cholesky_root_lower_exact=str(min(root_lowers))))


def _numerator_and_radius_bounds(z_batch, q_batch, geometry, degrees):
    """Enclose max_x[-d_x.Z+k_x(1-R)] and the positive common radius R.

    gamma_p bounds a length-p binary64 dot. 2*p*tiny adds a conservative
    absolute underflow allowance: each rounding error is at most u*abs(v)+tiny,
    with at most 2*p-1 operations and p<=6. All bound arithmetic rounds outward.
    """
    z, q = np.asarray(z_batch, dtype=np.float64), np.asarray(q_batch, dtype=np.float64)
    d, k = geometry.d, geometry.k
    p = d.shape[1]
    # These broad bounds cover the actual public geometry and generated samples,
    # and keep every product far from overflow; zero components are allowed.
    if (z.ndim != 2 or z.shape[1] != p or q.shape != (len(z),) or not 1 <= p <= 6 or
            not np.isfinite(z).all() or not np.isfinite(q).all() or
            np.max(np.abs(z), initial=0) > 2**100 or np.any(q < 2.0**-100) or np.any(q > 2.0**100) or
            not np.isfinite(d).all() or not np.isfinite(k).all() or np.max(np.abs(d)) > 2**100 or
            np.max(np.abs(k)) > 2**100 or not 1 <= degrees <= 10**6):
        raise ValueError('Inputs lie outside the supported finite pivot range')
    up = lambda value: np.nextafter(value, np.inf)
    down = lambda value: np.nextafter(value, -np.inf)
    u = F(1, 2**53)
    gamma = _float_up(p*u/(1-p*u))
    denominator = _float_down(1-F(gamma))
    underflow = 2*p*np.finfo(np.float64).tiny
    absolute_dot = up(up(np.abs(z)@np.abs(d).T+underflow)/denominator)
    absolute_z = up(up(np.abs(z).sum(axis=1)+underflow)/denominator)
    error = up(up(up(gamma*absolute_dot)+underflow)+up(geometry.delta_d*absolute_z[:, None]))
    dot = z@d.T
    dot_lo, dot_hi = down(dot-error), up(dot+error)
    r_lo, r_hi = down(np.sqrt(down(q/degrees))), up(np.sqrt(up(q/degrees)))
    one_lo, one_hi = down(1-r_hi)[:, None], up(1-r_lo)[:, None]
    k_lo, k_hi = down(k-geometry.delta_k), up(k+geometry.delta_k)
    if np.any(k_lo <= 0):
        raise ValueError('Require proved positive k for the public problem')
    product_lo = down(np.where(one_lo >= 0, one_lo*k_lo, one_lo*k_hi))
    product_hi = up(np.where(one_hi >= 0, one_hi*k_hi, one_hi*k_lo))
    base_lo = down(-dot_hi+product_lo).max(axis=1)
    base_hi = up(-dot_lo+product_hi).max(axis=1)
    return base_lo, base_hi, r_lo, r_hi


def score_bounds(z_batch, q_batch, criticals, geometry, degrees=3119):
    """Return batch-by-critical score bounds; upper<=0 is a certain event,
    while lower<=0 includes every possible event.
    """
    base_lo, base_hi, r_lo, r_hi = _numerator_and_radius_bounds(z_batch, q_batch, geometry, degrees)
    up = lambda value: np.nextafter(value, np.inf)
    down = lambda value: np.nextafter(value, -np.inf)
    criticals = list(map(_exact, criticals))
    if not criticals or min(criticals) < 0 or max(criticals) > 2**100:
        raise ValueError('Require nonnegative finite critical values')
    c_lo, c_hi = np.array(list(map(_float_down, criticals))), np.array(list(map(_float_up, criticals)))
    low = down(base_lo[:, None]-up(r_hi[:, None]*c_hi))
    high = up(base_hi[:, None]-down(r_lo[:, None]*c_lo))
    return low, high


def pivot_bounds(z_batch, q_batch, geometry, degrees=3119):
    """Return samplewise bounds of W=max_x[-d_x.Z+k_x(1-R)]/R.

    R is positive and common to every direction. Division uses the numerator
    sign at each endpoint, including intervals crossing zero, and rounds out.
    """
    base_lo, base_hi, r_lo, r_hi = _numerator_and_radius_bounds(z_batch, q_batch, geometry, degrees)
    low = np.nextafter(np.where(base_lo >= 0, base_lo/r_hi, base_lo/r_lo), -np.inf)
    high = np.nextafter(np.where(base_hi >= 0, base_hi/r_lo, base_hi/r_hi), np.inf)
    return low, high
