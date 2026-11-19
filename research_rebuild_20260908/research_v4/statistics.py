"""Per-design sufficient summaries without retaining copies of raw responses."""

from dataclasses import dataclass, field

from .problem import Design, Observation


@dataclass
class DesignStatistics:
    n: int = 0
    mean: tuple[float, float] = (0.0, 0.0)
    M2: tuple[float, float] = (0.0, 0.0)
    violation_count: int = 0

    def add(self, objectives: tuple[float, float], violation: bool) -> None:
        self.n += 1
        delta = tuple(y - mean for y, mean in zip(objectives, self.mean))
        new_mean = tuple(mean + d / self.n for mean, d in zip(self.mean, delta))
        self.M2 = tuple(m2 + d * (y - mean)
                        for m2, d, y, mean in zip(self.M2, delta, objectives, new_mean))
        self.mean = new_mean
        self.violation_count += int(violation)

    @property
    def sample_variance(self) -> tuple[float, float] | None:
        """Unbiased sample variance of individual responses, not of the mean."""
        if self.n < 2:
            return None
        return tuple(m2 / (self.n - 1) for m2 in self.M2)


@dataclass
class ReplicateStatistics:
    by_design: dict[Design, DesignStatistics] = field(default_factory=dict, init=False)
    n_observations: int = field(default=0, init=False)

    @property
    def n_designs(self) -> int:
        return len(self.by_design)

    def update(self, observation: Observation) -> DesignStatistics:
        """Group by physical design identity; normalized features are not keys."""
        key = observation.design
        if key not in self.by_design:
            self.by_design[key] = DesignStatistics()
        summary = self.by_design[key]
        summary.add(observation.objectives, observation.violation)
        self.n_observations += 1
        return summary
