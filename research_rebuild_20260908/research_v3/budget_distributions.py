"""Reliable fixed-look critical values for the medium-domain Gaussian study.

No observation or simulator is accessed. SciPy chooses candidate numbers only;
release requires outward CDF inequalities. Noncentral-t CDFs are bounded by
monotone normal values times outward chi-square bin masses, with explicit tails.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import heapq
from math import factorial, ceil, floor

from .certified_numeric import Interval, normal_cdf_interval, pi_interval

SUPPORTED_DEGREES = (59, 239, 959)
Z_PLUS = F(1281551565545, 10**12)
TARGET = F(39, 40)


def _degrees(value):
    if type(value) is not int or value not in SUPPORTED_DEGREES:
        raise ValueError("Only predeclared odd degrees 59, 239 and 959 are supported")
    return value


def _exact(value):
    if isinstance(value, F):
        return value
    if type(value) is int or isinstance(value, (str, Decimal)):
        return F(value)
    raise TypeError("Supply an exact Fraction, integer, decimal string, or Decimal")


def _probability(value):
    return Interval(max(Decimal(0), value.lo), min(Decimal(1), value.hi))


def _atan_nonnegative(value):
    multiplier = 1
    for _ in range(32):
        if value.hi <= Decimal('0.5'):
            break
        value = value / (1 + (1 + value.square()).sqrt())
        multiplier *= 2
    else:
        raise ArithmeticError("Atan argument reduction did not finish")
    term = total = value
    square = value.square()
    for index in range(512):
        following = term * square * (2*index+1) / (2*index+3)
        signed = -following if (index+1) % 2 else following
        if following.hi <= Decimal('1e-65'):
            endpoint = total + signed
            return multiplier * Interval(min(total.lo, endpoint.lo), max(total.hi, endpoint.hi))
        total = total + signed
        term = following
    raise ArithmeticError("Atan remainder bound was not reached")


@lru_cache(maxsize=256)
def _student_point(candidate, degrees):
    if candidate < 0:
        return 1 - _student_point(-candidate, degrees)
    if candidate == 0:
        return Interval.point(F(1, 2))
    k = (degrees-1)//2
    a = Interval.point(candidate)/Interval.point(degrees).sqrt()
    integral = _atan_nonnegative(a)
    base, power = 1+a.square(), Interval.point(1)
    for index in range(2, k+2):
        power = power*base
        integral = a/(2*(index-1)*power) + F(2*index-3, 2*(index-1))*integral
    coefficient = Interval.point(F(4**k*factorial(k)**2, factorial(2*k)))/pi_interval()
    return _probability(Interval.point(F(1, 2))+coefficient*integral)


def student_cdf_interval(value, degrees):
    degrees = _degrees(degrees)
    value = value if isinstance(value, Interval) else Interval.point(_exact(value))
    return Interval(_student_point(F(value.lo), degrees).lo,
                    _student_point(F(value.hi), degrees).hi)


@lru_cache(maxsize=65536)
def _chi_square_point(candidate, degrees):
    if candidate == 0:
        return Interval.point(0)
    x = Interval.point(candidate)
    probability = 2*normal_cdf_interval(x.sqrt())-1
    decrement = (2*x/pi_interval()).sqrt()*(-x/2).exp()
    for index in range((degrees-1)//2):
        probability = probability-decrement
        decrement = decrement*x/(2*index+3)
    return _probability(probability)


def chi_square_cdf_interval(value, degrees):
    degrees = _degrees(degrees)
    value = value if isinstance(value, Interval) else Interval.point(_exact(value))
    if value.lo < 0:
        raise ValueError("Chi-square argument must be nonnegative")
    return Interval(_chi_square_point(F(value.lo), degrees).lo,
                    _chi_square_point(F(value.hi), degrees).hi)


def _serial(value):
    return [str(value.lo), str(value.hi)]


@lru_cache(maxsize=3)
def _critical_values_cached(degrees):
    # Candidate generation has no inferential authority; assertions below do.
    from scipy.stats import t, chi2
    scale = 10**8
    student = F(ceil(float(t.ppf(.975, degrees))*scale)+1, scale)
    chi_square = F(floor(float(chi2.ppf(.025, degrees))*scale)-1, scale)
    student_cdf = student_cdf_interval(student, degrees)
    chi_cdf = chi_square_cdf_interval(chi_square, degrees)
    z_cdf = normal_cdf_interval(Interval.point(Z_PLUS))
    if F(student_cdf.lo) < TARGET or F(chi_cdf.hi) > 1-TARGET or F(z_cdf.lo) < F(9, 10):
        raise ArithmeticError("Candidate critical values failed outward probability checks")
    return (student, chi_square, student_cdf, chi_cdf, z_cdf)


def critical_values(degrees):
    """Fresh JSON-ready, verified .975 t upper and .025 chi-square lower."""
    degrees = _degrees(degrees)
    student, chi, tcdf, ccdf, zcdf = _critical_values_cached(degrees)
    return {"degrees": degrees, "sample_size": degrees+1,
            "student_upper": str(student), "chi_square_lower": str(chi),
            "student_cdf_interval": _serial(tcdf), "chi_square_cdf_interval": _serial(ccdf),
            "z_plus": str(Z_PLUS), "z_plus_cdf_interval": _serial(zcdf),
            "one_sided_error": "1/40", "fixed_look_total_error": "1/20",
            "candidate_rule": "SciPy candidate only: outward 1e-8 grid plus one extra grid step",
            "verified": True}


def noncentral_t_cdf_enclosure(degrees, critical, noncentrality_squared,
                              *, max_bins=8192, target=TARGET):
    """Bound F_nct(k;a), a=sqrt(a_squared), k>=0, by positive bin sums.

    Returns a certificate whether or not the target is reached. Every stored
    finite cell uses its chi-square mass and monotone Phi(k sqrt(q/nu)-a).
    Both omitted tails have lower zero and explicit outward mass upper bounds.
    """
    degrees = _degrees(degrees)
    critical, squared, target = _exact(critical), _exact(noncentrality_squared), _exact(target)
    if critical < 0 or squared < 0 or not 0 < target < 1:
        raise ValueError("Require k>=0, noncentrality squared>=0, and target in (0,1)")
    if type(max_bins) is not int or max_bins < 1:
        raise ValueError("max_bins must be a positive integer")
    a = Interval.point(squared).sqrt()
    qlo, qhi = F(degrees, 4), F(4*degrees)
    c_lo, c_hi = chi_square_cdf_interval(qlo, degrees), chi_square_cdf_interval(qhi, degrees)
    lower_tail = F(c_lo.hi)
    upper_tail = F((1-c_hi).hi)
    tail_upper = lower_tail+upper_tail
    normal_values = {}

    def normal_at(q):
        if q not in normal_values:
            argument = critical*Interval.point(q/F(degrees)).sqrt()-a
            normal_values[q] = normal_cdf_interval(argument)
        return normal_values[q]

    def cell(left, right):
        fl, fr = chi_square_cdf_interval(left, degrees), chi_square_cdf_interval(right, degrees)
        mass = _probability(fr-fl)
        gl, gr = normal_at(left), normal_at(right)
        lo = F(mass.lo)*F(gl.lo)
        hi = F(mass.hi)*F(gr.hi)
        return {"left": left, "right": right, "mass": mass, "normal_left": gl,
                "normal_right": gr, "lower": lo, "upper": hi}

    first = cell(qlo, qhi)
    leaves, heap = {0: first}, [(-(first['upper']-first['lower']), 0)]
    lower, upper = first['lower'], first['upper']+tail_upper
    serial_number = 0
    trace = []
    while lower < target and upper >= target and len(leaves) < max_bins:
        _, chosen = heapq.heappop(heap)
        old = leaves.pop(chosen)
        midpoint = (old['left']+old['right'])/2
        children = (cell(old['left'], midpoint), cell(midpoint, old['right']))
        lower -= old['lower']
        upper -= old['upper']
        child_ids = []
        for item in children:
            serial_number += 1
            child_ids.append(serial_number)
            leaves[serial_number] = item
            heapq.heappush(heap, (-(item['upper']-item['lower']), serial_number))
            lower += item['lower']
            upper += item['upper']
        trace.append({"parent_id": chosen, "left": str(old['left']), "right": str(old['right']),
                      "midpoint": str(midpoint), "children_ids": child_ids})
    lower, upper = max(F(0), lower), min(F(1), upper)
    packed = []
    for identity, item in sorted(leaves.items(), key=lambda pair: pair[1]['left']):
        packed.append({"id": identity, "left": str(item['left']), "right": str(item['right']),
                       "chi_square_mass_interval": _serial(item['mass']),
                       "normal_left_interval": _serial(item['normal_left']),
                       "normal_right_interval": _serial(item['normal_right']),
                       "contribution_lower_exact": str(item['lower']),
                       "contribution_upper_exact": str(item['upper'])})
    return {"degrees": degrees, "critical_upper": str(critical),
            "noncentrality_squared_exact": str(squared), "noncentrality_interval": _serial(a),
            "cdf_lower": str(lower), "cdf_upper": str(upper), "target": str(target),
            "verified": lower >= target, "proved_below_target": upper < target,
            "bins": len(leaves), "max_bins": max_bins,
            "domain": [str(qlo), str(qhi)],
            "omitted_tail_lower": "0", "omitted_tail_upper_exact": str(tail_upper),
            "lower_tail_mass_upper_exact": str(lower_tail),
            "upper_tail_mass_upper_exact": str(upper_tail),
            "leaves": packed, "split_trace": trace,
            "method": "monotone positive normal/chi-square bin sums with explicit tails"}


def nct_upper_critical(degrees, noncentrality_squared, *, max_bins=8192,
                       paddings=(F(1, 100), F(1, 50), F(1, 20))):
    """Return an outward-verified conservative .975 NCT critical, or fail.

    Paddings are fixed candidate choices, not claimed quantile error bounds.
    No unverified candidate is returned. The NCT proof is independent of the
    floating ppf; changing that proposal may only cause failure or conservatism.
    """
    from scipy.stats import nct
    from math import sqrt
    degrees, squared = _degrees(degrees), _exact(noncentrality_squared)
    if squared < 0:
        raise ValueError("Noncentrality squared must be nonnegative")
    scale = 10**8
    proposal = float(nct.ppf(.975, degrees, sqrt(float(squared))))
    base = F(ceil(proposal*scale), scale)
    attempts = []
    for padding in paddings:
        padding = _exact(padding)
        if padding <= 0:
            raise ValueError("Candidate paddings must be positive")
        result = noncentral_t_cdf_enclosure(degrees, base+padding, squared, max_bins=max_bins)
        attempts.append({"padding": str(padding), "cdf_lower": result['cdf_lower'],
                         "cdf_upper": result['cdf_upper'], "bins": result['bins'],
                         "verified": result['verified']})
        if result['verified']:
            result.update({"critical_padding": str(padding), "candidate_base_exact": str(base),
                           "candidate_rule": "SciPy .975 ppf candidate on 1e-8 grid plus declared padding",
                           "attempts": attempts})
            return result
    raise ArithmeticError("No NCT candidate certified within the declared bin budget: "+str(attempts))
