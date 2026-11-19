"""Black-box biobjective minimization with P(G(x) > 0) <= alpha.

One simulator call returns both raw objectives and one raw constraint response.
The public specification describes either a continuous box or an implicit
integer domain. Randomness belongs to the simulator closure.
"""

from dataclasses import dataclass, field
from itertools import islice
from math import isfinite
from typing import Callable, ClassVar, Iterable, Sequence

from .discrete import DiscreteDomain


Design = tuple[int | float, ...]
Simulator = Callable[[Design], tuple[float, float, float]]


@dataclass(frozen=True)
class ProblemSpec:
    bounds: tuple[tuple[float, float], ...]
    max_violation_probability: float = 0.1
    n_objectives: ClassVar[int] = 2
    objective_directions: ClassVar[tuple[str, str]] = ("min", "min")

    def __post_init__(self):
        bounds = tuple((float(lo), float(hi)) for lo, hi in self.bounds)
        if not bounds or any(not (isfinite(lo) and isfinite(hi) and lo <= hi)
                             for lo, hi in bounds):
            raise ValueError("bounds must be nonempty finite closed intervals")
        alpha = float(self.max_violation_probability)
        if not 0 <= alpha <= 1:
            raise ValueError("max_violation_probability must lie in [0, 1]")
        object.__setattr__(self, "bounds", bounds)
        object.__setattr__(self, "max_violation_probability", alpha)

    @property
    def dimension(self) -> int:
        return len(self.bounds)

    def validate_design(self, design: Sequence[float]) -> Design:
        point = tuple(float(x) for x in design)
        if len(point) != self.dimension or any(
            not isfinite(x) or not lo <= x <= hi
            for x, (lo, hi) in zip(point, self.bounds)
        ):
            raise ValueError("design must lie in the problem's continuous box")
        return point


@dataclass(frozen=True)
class DiscreteProblemSpec:
    domain: DiscreteDomain
    max_violation_probability: float = 0.05
    n_objectives: ClassVar[int] = 2
    objective_directions: ClassVar[tuple[str, str]] = ("min", "min")

    def __post_init__(self):
        alpha = float(self.max_violation_probability)
        if not 0 <= alpha <= 1:
            raise ValueError("max_violation_probability must lie in [0, 1]")
        object.__setattr__(self, "max_violation_probability", alpha)

    @property
    def dimension(self) -> int:
        return self.domain.dimension

    def validate_design(self, design) -> tuple[int, ...]:
        return self.domain.validate_design(design)


@dataclass(frozen=True)
class Observation:
    design: Design
    objectives: tuple[float, float]
    constraint: float

    def __post_init__(self):
        objectives = tuple(float(y) for y in self.objectives)
        constraint = float(self.constraint)
        if len(objectives) != 2 or not all(map(isfinite, objectives + (constraint,))):
            raise ValueError("simulator must return two finite objectives and a finite G")
        object.__setattr__(self, "design", tuple(self.design))
        object.__setattr__(self, "objectives", objectives)
        object.__setattr__(self, "constraint", constraint)

    @property
    def violation(self) -> bool:
        """The raw event indicator; equality G=0 is not a violation."""
        return self.constraint > 0


class BudgetExhausted(RuntimeError):
    pass


@dataclass
class EvaluationBudget:
    """Count attempted vector simulator calls, including calls that raise.

    A driver needs only evaluate/evaluate_batch and the public problem spec.
    The supplied callable need not disclose means, variances or an oracle.
    Completed counts include only calls returning a valid Observation.
    """

    limit: int
    simulator: Simulator = field(repr=False)
    spec: ProblemSpec | DiscreteProblemSpec
    attempted: int = field(default=0, init=False)
    completed: int = field(default=0, init=False)
    phase_attempted: dict[str, int] = field(default_factory=dict, init=False)
    phase_completed: dict[str, int] = field(default_factory=dict, init=False)

    def __post_init__(self):
        if not isinstance(self.limit, int) or self.limit < 0:
            raise ValueError("limit must be a nonnegative integer number of calls")

    @property
    def remaining(self) -> int:
        return self.limit - self.attempted

    def evaluate(self, design: Sequence[float], phase: str = "sampling") -> Observation:
        if self.remaining == 0:
            raise BudgetExhausted("vector simulator call budget exhausted")
        point = self.spec.validate_design(design)
        self.attempted += 1
        self.phase_attempted[phase] = self.phase_attempted.get(phase, 0) + 1
        y1, y2, g = self.simulator(point)
        result = Observation(point, (y1, y2), g)
        self.completed += 1
        self.phase_completed[phase] = self.phase_completed.get(phase, 0) + 1
        return result

    def evaluate_batch(self, designs: Iterable[Sequence[float]],
                       phase: str = "sampling") -> tuple[Observation, ...]:
        """Evaluate the affordable prefix; return actual, not requested, results.

        Errors propagate with attempted calls already charged. No extra design
        is consumed from an iterator after the available budget is used.
        """
        return tuple(self.evaluate(point, phase) for point in islice(designs, self.remaining))
