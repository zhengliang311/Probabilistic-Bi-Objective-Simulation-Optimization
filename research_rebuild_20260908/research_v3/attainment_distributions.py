"""Outward distribution calculations for the declared fixed-look attainment study.

Only df 11, 23 and 31 are included. All probability decisions are justified by
Decimal intervals; the historical floating quantile calculations merely chose
the rational constants below. No simulation or observed data are used here.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
from math import factorial

from .certified_numeric import Interval, normal_cdf_interval, pi_interval


SUPPORTED_DEGREES = (11, 23, 31)
Z_PLUS = F(1281551565545, 10**12)
TAIL_CUTOFF = F(256)
ONE_SIDED_ERROR = F(1, 40)
CRITICAL_CANDIDATES = {
    11: (F(22009851601, 10**10), F(38157482522, 10**10)),
    23: (F(20686576105, 10**10), F(116885519224, 10**10)),
    31: (F(20395134464, 10**10), F(175387385814, 10**10)),
}


def _degrees(value):
    if type(value) is not int or value not in SUPPORTED_DEGREES:
        raise ValueError("Only predeclared degrees 11, 23 and 31 are supported")
    return value


def _point_rational(value):
    if isinstance(value, F):
        return value
    if type(value) is int or isinstance(value, (str, Decimal)):
        return F(value)
    raise TypeError("Use exact rational, integer, string or Decimal inputs; floats are unsupported")


def _range(value):
    return value if isinstance(value, Interval) else Interval.point(_point_rational(value))


def _probability(value):
    return Interval(max(Decimal(0), value.lo), min(Decimal(1), value.hi))


def _integer_power(value, exponent):
    result = Interval.point(1)
    while exponent:
        if exponent % 2:
            result = result * value
        exponent //= 2
        if exponent:
            value = value.square()
    return result


def _atan_nonnegative(value):
    """Repeated half-angle reduction followed by an alternating-series bound."""
    if value.lo < 0:
        raise ValueError("The internal atan argument must be nonnegative")
    if value.hi == 0:
        return Interval.point(0)
    multiplier = 1
    for _ in range(32):
        if value.hi <= Decimal('0.5'):
            break
        value = value / (1 + (1 + value.square()).sqrt())
        multiplier *= 2
    else:
        raise ArithmeticError("The bounded atan range reduction did not finish")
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
    raise ArithmeticError("The atan series did not reach its fixed remainder bound")


@lru_cache(maxsize=128)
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
    """Enclose the odd-df Student CDF at every point of a finite input interval."""
    degrees, value = _degrees(degrees), _range(value)
    return Interval(_student_point(F(value.lo), degrees).lo, _student_point(F(value.hi), degrees).hi)


@lru_cache(maxsize=32768)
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


def _chi_range(value, degrees):
    degrees, value = _degrees(degrees), _range(value)
    if value.lo < 0 or value.hi > Decimal(256):
        raise ValueError("The predeclared chi-square range is [0,256]")
    return value, degrees


def chi_square_cdf_interval(value, degrees):
    """Monotone endpoint enclosure of F_df over the closed input interval."""
    value, degrees = _chi_range(value, degrees)
    return Interval(_chi_square_point(F(value.lo), degrees).lo,
                    _chi_square_point(F(value.hi), degrees).hi)


@lru_cache(maxsize=3)
def _density_factor(degrees):
    k = (degrees-1)//2
    # Gamma(k+1/2)=(2k)! sqrt(pi)/(4^k k!).
    return Interval.point(F(2**k*factorial(k), factorial(2*k)))/(2*pi_interval()).sqrt()


@lru_cache(maxsize=32768)
def _density_point(candidate, degrees):
    if candidate == 0:
        return Interval.point(0)  # All supported df are strictly greater than two.
    x = Interval.point(candidate)
    k = (degrees-1)//2
    return _density_factor(degrees)*_integer_power(x, k-1)*x.sqrt()*(-x/2).exp()


def chi_square_density_interval(value, degrees):
    """Range enclosure using nonnegativity and the unique mode df-2.

    The density increases to df-2 and decreases thereafter, so an interval
    needs its two endpoint values and its mode, when contained. This avoids
    an unnecessarily wide natural interval product of x and exp(-x/2).
    """
    value, degrees = _chi_range(value, degrees)
    left = _density_point(F(value.lo), degrees)
    right = _density_point(F(value.hi), degrees)
    high = max(left.hi, right.hi)
    mode = F(degrees-2)
    if F(value.lo) <= mode <= F(value.hi):
        high = max(high, _density_point(mode, degrees).hi)
    return Interval(min(left.lo, right.lo), high)


def chi_square_mass_interval(left, right, degrees):
    """Enclose P(a<=Q<=b), allowing ordered interval enclosures of a and b.

    Continuous Q makes endpoint inclusivity irrelevant. Overlapping endpoint
    enclosures are permitted when at least one a<=b pair exists; mass zero is
    then a valid lower bound. Inputs with every a>b are rejected.
    """
    left, degrees = _chi_range(left, degrees)
    right, _ = _chi_range(right, degrees)
    if left.lo > right.hi:
        raise ValueError("Mass endpoints have no nonnegative-width realization")
    return _probability(chi_square_cdf_interval(right, degrees)-chi_square_cdf_interval(left, degrees))


def chi_square_tail_interval(degrees, cutoff=TAIL_CUTOFF):
    """Reliable P(Q>cutoff) enclosure; the default is the declared cutoff 256."""
    return _probability(1-chi_square_cdf_interval(cutoff, degrees))


def chi_square_tail_upper(degrees, cutoff=TAIL_CUTOFF):
    return F(chi_square_tail_interval(degrees, cutoff).hi)


@lru_cache(maxsize=1)
def _z_plus_probability():
    result = normal_cdf_interval(Interval.point(Z_PLUS))
    if F(result.lo) < F(9, 10):
        raise ArithmeticError("The declared rational z_plus is not proved conservative")
    return result


def verified_single_look_constants(degrees):
    """Return fresh JSON-ready constants after reliable one-sided CDF checks."""
    degrees = _degrees(degrees)
    student, chi_square = CRITICAL_CANDIDATES[degrees]
    student_cdf = student_cdf_interval(student, degrees)
    chi_cdf = chi_square_cdf_interval(chi_square, degrees)
    z_probability = _z_plus_probability()
    if F(student_cdf.lo) < F(39, 40) or F(chi_cdf.hi) > F(1, 40):
        raise ArithmeticError("The rational single-look constants failed reliable CDF checks")
    return {"degrees_of_freedom": degrees, "sample_size": degrees+1,
            "student_upper_critical": str(student), "chi_square_lower_critical": str(chi_square),
            "student_cdf_interval": [str(student_cdf.lo), str(student_cdf.hi)],
            "chi_square_cdf_interval": [str(chi_cdf.lo), str(chi_cdf.hi)],
            "one_sided_error_allocation": "1/40", "fixed_look_joint_error_bound": "1/20",
            "z_plus": str(Z_PLUS), "z_plus_cdf_interval": [str(z_probability.lo), str(z_probability.hi)],
            "candidate_generation": "historical scipy .975 t ceiling / .025 chi-square floor on 1e-10 grid; reliable CDF checks define validity",
            "scope": "one predeclared fixed sample size; not the old two-look comparison or arbitrary stopping"}
