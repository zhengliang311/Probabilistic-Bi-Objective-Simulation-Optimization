"""Tan Weibull tail-shape problems with fixed physical constraint SD.

This separate regime retains the existing design-dependent shape k(x), scale
s(x), and 95th-quantile margin Delta(x). For unit-scale W_k ~ Weibull(k),

    G(x) = Delta(x) + s(x) [W_k - q_.95(W_k)] / sd(W_k).

Thus the conditional physical SD of G is s(x) at every design, even while its
standardized tail shape changes. Only ``spec`` and ``make_simulator`` are
learner inputs; analytic moments, risk, and reference designs are evaluator
information. No saved responses from the original-scale regime are reused.
"""

from math import exp, gamma, sqrt

from .tan_tail_shape_benchmarks import TanTailShapeBenchmark, _LOG_INV_ALPHA


def _weibull_sd(shape: float) -> float:
    """Exact unit-scale Weibull SD from its first two Gamma moments."""
    first = gamma(1 + 1 / shape)
    second = gamma(1 + 2 / shape)
    return sqrt(second - first * first)


class TanTailShapeStandardizedBenchmark(TanTailShapeBenchmark):
    """The original tail-shape design map with standardized G innovations."""

    def violation_probability(self, design):
        shape = self.tail_shape(design)
        scale = self.noise_scale(design)
        delta = self.chance_margin(design)
        threshold = _LOG_INV_ALPHA ** (1 / shape) - (
            _weibull_sd(shape) * delta / scale)
        return exp(-threshold ** shape) if threshold > 0 else 1.0

    def mean_response(self, design):
        f1, f2, _ = self.base.mean_response(design)
        shape = self.tail_shape(design)
        scale = self.noise_scale(design)
        mean_w = gamma(1 + 1 / shape)
        quantile_w = _LOG_INV_ALPHA ** (1 / shape)
        g_mean = self.chance_margin(design) + (
            scale * (mean_w - quantile_w) / _weibull_sd(shape))
        return f1, f2, g_mean

    def make_simulator(self, rng):
        """Draw independent objective and standardized Weibull G innovations."""
        def simulate(design):
            f1, f2, _ = self.base.mean_response(design)
            shape = self.tail_shape(design)
            scale = self.noise_scale(design)
            y1, y2 = rng.normal(0.0, scale, size=2)
            g = (self.chance_margin(design)
                 + scale * (rng.weibull(shape) - _LOG_INV_ALPHA ** (1 / shape))
                 / _weibull_sd(shape))
            return float(f1 + y1), float(f2 + y2), float(g)
        return simulate
