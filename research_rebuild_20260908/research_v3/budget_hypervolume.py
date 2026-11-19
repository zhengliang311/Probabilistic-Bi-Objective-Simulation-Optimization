"""Exact capacity-three hypervolume maximization in two dimensions.

All eligible designs are considered. Dominated points are removed in the
same order as continuous_quality_bounds._optimal_hv: sort by (x,y,key),
retain only a strict new minimum y. Equal objective pairs retain the smallest
key. Ties between portfolios on that frontier use the lexicographically
smallest sorted key tuple, including the empty portfolio when all areas are
zero. This is not a promise to retain redundant dominated points for ties.

On the frontier, x strictly increases and y strictly decreases. For a
portfolio of size k ending at j, with z_j=1-x_j,

    V[k,j] = max_{i<j} (V[k-1,i] + z_j*y_i) - z_j*y_j.

The transition is a maximum of lines with slopes -y_i at queries x_j-1.
Both slopes and queries strictly increase. A deque hull therefore computes
each cardinality layer in linear time. Redundancy and tie comparisons are
exact, using no intersections rounded to floats. Sorting costs O(n log n),
and the dynamic program O(capacity*m), for m frontier points, apart from
integer/rational bit complexity.

Modest common-denominator lattices use integer arithmetic throughout the
DP. Otherwise the identical hull runs directly on Fractions, avoiding an
unbounded common-denominator expansion. Reference is fixed at (1,1).
"""
from __future__ import annotations

from collections import deque
from fractions import Fraction
from math import lcm


_LATTICE_DENOMINATOR_BITS = 256


def _exact(value):
    if isinstance(value, Fraction):
        return value
    if type(value) is int or type(value) is str:
        return Fraction(value)
    raise TypeError("Objectives require exact Fraction, int, or rational string values")


def _coordinates(points):
    """Return exact x,y coordinates and an area denominator, or F units."""
    dx = dy = 1
    for x, y in points:
        dx, dy = lcm(dx, x.denominator), lcm(dy, y.denominator)
        if max(dx.bit_length(), dy.bit_length()) > _LATTICE_DENOMINATOR_BITS:
            return points, Fraction(1), Fraction(1)
    integer_points = [(x.numerator*(dx//x.denominator),
                       y.numerator*(dy//y.denominator)) for x, y in points]
    return integer_points, dx, dy


def _add_line(hull, line):
    # A line is (slope, intercept, sorted_old_keys); slopes strictly increase.
    # Only strict reversal removes a middle line. At equality all three may
    # tie at one queried point, where the middle tuple might be smallest.
    while len(hull) >= 2:
        first, second = hull[-2], hull[-1]
        if ((first[1]-second[1])*(line[0]-second[0]) >
                (second[1]-line[1])*(second[0]-first[0])):
            hull.pop()
        else:
            break
    hull.append(line)


def _query(hull, query):
    current = hull[0]
    value = current[0]*query + current[1]
    chosen = current[2]
    while len(hull) >= 2:
        following = hull[1]
        other = following[0]*query + following[1]
        if other < value:
            break
        if other > value:
            chosen = following[2]
        elif following[2] < chosen:
            chosen = following[2]
        # A popped tie can still supply the current answer. For every later
        # strictly larger query, the retained larger slope is strictly better.
        value = other
        hull.popleft()
    return value, chosen


def optimal_hypervolume(objectives, eligible_keys, capacity=3):
    """Return (exact Fraction area, sorted key tuple) for at most capacity.

    Objectives must be an indexable/iterable sequence of pairs in [0,1]^2;
    finite exact Fraction, int and rational strings are accepted, floats and
    booleans are rejected. Keys must be distinct Python ints in range.
    Capacity is an exact Python integer in {0,1,2,3}. Empty eligibility and
    zero capacity return (Fraction(0), ()) after input validation.
    """
    if type(capacity) is not int or not 0 <= capacity <= 3:
        raise ValueError("Capacity must be an exact integer in {0,1,2,3}")
    pairs = []
    for row in objectives:
        row = tuple(row)
        if len(row) != 2:
            raise ValueError("Every design requires exactly two objectives")
        pair = tuple(_exact(value) for value in row)
        if any(value < 0 or value > 1 for value in pair):
            raise ValueError("Minimization objectives must lie in [0,1]^2")
        pairs.append(pair)
    keys = tuple(eligible_keys)
    if (any(type(key) is not int or not 0 <= key < len(pairs) for key in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError("Eligible keys must be distinct exact integers in range")
    if not capacity or not keys:
        return Fraction(0), ()

    frontier = []
    best_second = Fraction(2)
    for key in sorted(keys, key=lambda key: (*pairs[key], key)):
        if pairs[key][1] < best_second:
            frontier.append(key)
            best_second = pairs[key][1]
    coordinates, unit_x, unit_y = _coordinates([pairs[key] for key in frontier])
    previous = [None]*len(frontier)
    best_value, best_keys = 0, ()
    for size in range(1, min(capacity, len(frontier))+1):
        current = [None]*len(frontier)
        hull = deque()
        for index, key in enumerate(frontier):
            x, y = coordinates[index]
            if size == 1:
                value, selected = (unit_x-x)*(unit_y-y), (key,)
            else:
                # Only states ending strictly before this design can enter.
                if index and previous[index-1] is not None:
                    old_value, old_keys = previous[index-1]
                    _add_line(hull, (-coordinates[index-1][1], old_value, old_keys))
                if not hull:
                    continue
                line_value, old_keys = _query(hull, x-unit_x)
                value = line_value-(unit_x-x)*y
                selected = tuple(sorted(old_keys+(key,)))
            current[index] = value, selected
            if value > best_value or value == best_value and selected < best_keys:
                best_value, best_keys = value, selected
        previous = current
    # The denominator is one for the direct Fraction path.
    return Fraction(best_value)/(unit_x*unit_y), best_keys


__all__ = ["optimal_hypervolume"]
