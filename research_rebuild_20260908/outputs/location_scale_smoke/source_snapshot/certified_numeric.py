"""Outward Decimal intervals for the small continuous Gaussian reference.

Arithmetic uses directed rounding. Decimal exp/ln use their documented
correct rounding, padded by one representable neighbour. Normal probabilities
use a Machin enclosure of pi and an integrated alternating exponential series;
the remote tail uses the proved bound Q(z) <= exp(-z*z/2)/2 for z >= 0.
This relies on Python Decimal/libmpdec semantics, not a verified RNG.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, Context, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN
from fractions import Fraction
from functools import lru_cache

PRECISION = 80
_DOWN = Context(prec=PRECISION, rounding=ROUND_FLOOR)
_UP = Context(prec=PRECISION, rounding=ROUND_CEILING)
_NEAR = Context(prec=PRECISION, rounding=ROUND_HALF_EVEN)


def _decimal(value):
    if isinstance(value, Decimal):
        return value
    if type(value) is int or isinstance(value, str):
        return Decimal(value)
    raise TypeError("Use explicit integers, decimal strings, Decimal or Fraction, not floats")


@dataclass(frozen=True)
class Interval:
    lo: Decimal
    hi: Decimal

    def __post_init__(self):
        if not isinstance(self.lo, Decimal) or not isinstance(self.hi, Decimal):
            raise TypeError("Interval endpoints must be Decimal")
        if not self.lo.is_finite() or not self.hi.is_finite() or self.lo > self.hi:
            raise ValueError("Require ordered finite endpoints")

    @classmethod
    def point(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, Fraction):
            a, b = Decimal(value.numerator), Decimal(value.denominator)
            return cls(_DOWN.divide(a, b), _UP.divide(a, b))
        number = _decimal(value)
        return cls(number, number)

    def __add__(self, other):
        other = self.point(other)
        return Interval(_DOWN.add(self.lo, other.lo), _UP.add(self.hi, other.hi))

    __radd__ = __add__

    def __neg__(self):
        return Interval(self.hi.copy_negate(), self.lo.copy_negate())

    def __sub__(self, other):
        return self + (-self.point(other))

    def __rsub__(self, other):
        return self.point(other) - self

    def __mul__(self, other):
        other = self.point(other)
        pairs = [(a, b) for a in (self.lo, self.hi) for b in (other.lo, other.hi)]
        return Interval(min(_DOWN.multiply(a, b) for a, b in pairs),
                        max(_UP.multiply(a, b) for a, b in pairs))

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = self.point(other)
        if other.lo <= 0 <= other.hi:
            raise ZeroDivisionError("An interval divisor cannot contain zero")
        pairs = [(a, b) for a in (self.lo, self.hi) for b in (other.lo, other.hi)]
        return Interval(min(_DOWN.divide(a, b) for a, b in pairs),
                        max(_UP.divide(a, b) for a, b in pairs))

    def __rtruediv__(self, other):
        return self.point(other) / self

    def square(self):
        products = self * self
        return Interval(Decimal(0), products.hi) if self.lo <= 0 <= self.hi else products

    def log(self):
        if self.lo <= 0:
            raise ValueError("Log requires a strictly positive interval")
        return Interval(Decimal(0) if self.lo == 1 else _NEAR.next_minus(_NEAR.ln(self.lo)),
                        Decimal(0) if self.hi == 1 else _NEAR.next_plus(_NEAR.ln(self.hi)))

    def exp(self):
        return Interval(Decimal(1) if self.lo == 0 else max(Decimal(0), _NEAR.next_minus(_NEAR.exp(self.lo))),
                        Decimal(1) if self.hi == 0 else _NEAR.next_plus(_NEAR.exp(self.hi)))

    def sqrt(self):
        if self.lo < 0:
            raise ValueError("Square root requires a nonnegative interval")
        low = max(Decimal(0), _NEAR.next_minus(_NEAR.sqrt(self.lo)))
        high = Decimal(0) if self.hi == 0 else _NEAR.next_plus(_NEAR.sqrt(self.hi))
        # Exact rational verification makes the enclosure independent of an
        # unstated square-root rounding mode in a platform implementation.
        if Fraction(low)**2 > Fraction(self.lo) or Fraction(high)**2 < Fraction(self.hi):
            raise ArithmeticError("Square-root endpoint verification failed")
        return Interval(low, high)


def _atan_reciprocal(q, count=90):
    total = sum(((-1)**n * Fraction(1, (2*n + 1)*q**(2*n + 1))
                 for n in range(count)), Fraction(0))
    following = (-1)**count * Fraction(1, (2*count + 1)*q**(2*count + 1))
    return Interval(Interval.point(min(total, total + following)).lo,
                    Interval.point(max(total, total + following)).hi)


@lru_cache(maxsize=1)
def pi_interval():
    return 16 * _atan_reciprocal(5) - 4 * _atan_reciprocal(239)


@lru_cache(maxsize=1)
def _normal_density_factor():
    return 1 / (2*pi_interval()).sqrt()


def _positive_normal_cdf(z: Decimal):
    if z == 0:
        return Interval.point("0.5")
    x = Interval.point(z)
    if z >= 10:
        tail = ((-x.square()/2).exp()) / 2
        return Interval((1-tail).lo, Decimal(1))
    # Integral from 0 to z of exp(-t^2/2) dt. Once decreasing, an
    # alternating-series remainder lies between zero and the next signed term.
    term = x
    total = x
    square = x.square()
    for n in range(2000):
        following = term * square * (2*n+1) / (2*(n+1)*(2*n+3))
        signed = -following if (n+1) % 2 else following
        if following.hi < Decimal("1e-45") and Decimal(2*(n+1)) >= square.hi:
            endpoint = total + signed
            integral = Interval(min(total.lo, endpoint.lo), max(total.hi, endpoint.hi))
            probability = Interval.point("0.5") + _normal_density_factor()*integral
            return Interval(max(Decimal(0), probability.lo), min(Decimal(1), probability.hi))
        total = total + signed
        term = following
    raise ArithmeticError("Normal probability series did not meet its remainder bound")


def _scalar_normal_cdf(z):
    if z >= 0:
        return _positive_normal_cdf(z)
    return 1 - _positive_normal_cdf(z.copy_negate())


def normal_cdf_interval(z):
    """An enclosure of Phi(z) for every z in the supplied interval."""
    z = Interval.point(z)
    return Interval(_scalar_normal_cdf(z.lo).lo, _scalar_normal_cdf(z.hi).hi)
