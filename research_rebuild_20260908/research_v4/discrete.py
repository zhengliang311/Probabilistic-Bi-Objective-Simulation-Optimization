"""Implicit Cartesian products of integer levels; never enumerate the product."""

from dataclasses import dataclass
from math import prod
from numbers import Integral
from typing import Sequence


IntegerDesign = tuple[int, ...]


def _integer(value) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError("design coordinates and levels must be integers")
    return int(value)


@dataclass(frozen=True)
class DiscreteDomain:
    levels: tuple[tuple[int, ...] | range, ...]

    def __post_init__(self):
        levels = tuple(axis if isinstance(axis, range) else tuple(map(_integer, axis))
                       for axis in self.levels)
        if not levels or any(len(axis) == 0 for axis in levels):
            raise ValueError("domain must have nonempty coordinate levels")
        if any(not isinstance(axis, range) and len(set(axis)) != len(axis) for axis in levels):
            raise ValueError("coordinate levels must be distinct")
        object.__setattr__(self, "levels", levels)

    @property
    def dimension(self) -> int:
        return len(self.levels)

    @property
    def cardinality(self) -> int:
        return prod(map(len, self.levels))

    @property
    def bounds(self) -> tuple[tuple[int, int], ...]:
        return tuple((min(axis[0], axis[-1]), max(axis[0], axis[-1]))
                     if isinstance(axis, range) else (min(axis), max(axis))
                     for axis in self.levels)

    def validate_design(self, design: Sequence[int]) -> IntegerDesign:
        point = tuple(map(_integer, design))
        if len(point) != self.dimension or any(x not in axis for x, axis in zip(point, self.levels)):
            raise ValueError("design does not belong to the discrete domain")
        return point

    def normalize(self, design: Sequence[int]) -> tuple[float, ...]:
        """Feature coordinates only; use the original integers as design identity."""
        point = self.validate_design(design)
        return tuple(0.0 if lo == hi else (x - lo) / (hi - lo)
                     for x, (lo, hi) in zip(point, self.bounds))

    def sample(self, rng) -> IntegerDesign:
        """Independent uniform level indices using a NumPy Generator."""
        return tuple(axis[int(rng.integers(len(axis)))] for axis in self.levels)

    def mutate(self, rng, design: Sequence[int], n_changes: int = 1) -> IntegerDesign:
        """Change exactly n_changes distinct nonconstant coordinates uniformly.

        Each new coordinate value is sampled from its other legal levels;
        neither the Cartesian domain nor the full neighborhood is materialized.
        """
        point = list(self.validate_design(design))
        count = _integer(n_changes)
        mutable = [i for i, axis in enumerate(self.levels) if len(axis) > 1]
        if not 0 <= count <= len(mutable):
            raise ValueError("n_changes must not exceed the number of nonconstant coordinates")
        for i in rng.choice(mutable, size=count, replace=False):
            axis = self.levels[int(i)]
            old = axis.index(point[i])
            new = int(rng.integers(len(axis) - 1))
            point[i] = axis[new + (new >= old)]
        return tuple(point)
