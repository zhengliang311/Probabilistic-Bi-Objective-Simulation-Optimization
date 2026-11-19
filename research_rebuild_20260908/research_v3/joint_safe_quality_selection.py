"""Joint working-model safety and quality with an exact integer HV reference."""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations
from math import isfinite, lcm

import numpy as np

from .budget_hypervolume import _add_line, _query, _exact

Z_HIGH = F('1.281551565545')
SELECTION_DEGREES, VALIDATION_DEGREES = 776, 2337


@dataclass(frozen=True)
class IntegerObjectives:
    coordinates: tuple
    order: np.ndarray
    y: np.ndarray
    unit_x: int
    unit_y: int
    area_denominator: int

    def reference_hv(self, feasible):
        """Exact capacity-three optima, reusing the static objective order."""
        feasible = np.asarray(feasible)
        if feasible.dtype != np.bool_ or feasible.ndim != 2 or feasible.shape[1] != len(self.coordinates):
            raise ValueError('Require one Boolean feasibility column per objective')
        values = np.zeros(len(feasible), dtype=np.int64)
        for sample, mask in enumerate(feasible):
            eligible = self.order[mask[self.order]]
            if not len(eligible):
                continue
            y = self.y[eligible]
            keep = np.r_[True, y[1:] < np.minimum.accumulate(y)[:-1]]
            frontier = [self.coordinates[int(k)] for k in eligible[keep]]
            previous, best = [None]*len(frontier), 0
            for size in range(1, min(3, len(frontier))+1):
                current, hull = [None]*len(frontier), deque()
                for j, (x, y) in enumerate(frontier):
                    if size == 1:
                        value = (self.unit_x-x)*(self.unit_y-y)
                    else:
                        if j and previous[j-1] is not None:
                            _add_line(hull, (-frontier[j-1][1], previous[j-1], ()))
                        if not hull:
                            continue
                        value = _query(hull, x-self.unit_x)[0]-(self.unit_x-x)*y
                    current[j], best = value, max(best, value)
                previous = current
            values[sample] = best
        return values

    def pattern_areas(self, keys):
        """All at most eight integer rectangle-union areas for one portfolio."""
        areas = np.zeros(1 << len(keys), dtype=np.int64)
        for mask in range(1, len(areas)):
            retained = [key for j, key in enumerate(keys) if mask & (1 << j)]
            value = 0
            for size in range(1, len(retained)+1):
                for subset in combinations(retained, size):
                    x = max(self.coordinates[k][0] for k in subset)
                    y = max(self.coordinates[k][1] for k in subset)
                    value += (1 if size % 2 else -1)*(self.unit_x-x)*(self.unit_y-y)
            areas[mask] = value
        return areas


def prepare_objectives(objectives):
    """Validate rational objectives and sort integer coordinates only once."""
    pairs = tuple(tuple(_exact(v) for v in row) for row in objectives)
    if not pairs or any(len(row) != 2 or any(v < 0 or v > 1 for v in row) for row in pairs):
        raise ValueError('Require nonempty two-objective minimization data in [0,1]')
    dx = lcm(*(x.denominator for x, y in pairs))
    dy = lcm(*(y.denominator for x, y in pairs))
    if dx*dy > np.iinfo(np.int64).max:
        raise ValueError('The exact objective lattice must fit the int64 output area')
    points = tuple((x.numerator*(dx//x.denominator), y.numerator*(dy//y.denominator)) for x, y in pairs)
    order = np.array(sorted(range(len(points)), key=lambda k: (*points[k], k)), dtype=np.int64)
    return IntegerObjectives(points, order, np.array([p[1] for p in points], dtype=np.int64), dx, dy, dx*dy)


def draw_joint(beta_s, sse_s, c_s, c_v, size, seed_entropy):
    """Draw QS, QV, ZS, ZV in order, sharing theta and sigma across designs."""
    beta = np.asarray(beta_s, dtype=float)
    cs, cv = np.asarray(c_s, dtype=float), np.asarray(c_v, dtype=float)
    sse = float(sse_s)
    if (beta.shape != (6,) or cs.shape != (6, 6) or cv.shape != (6, 6)
            or not np.isfinite(beta).all() or not np.isfinite(cs).all() or not np.isfinite(cv).all()
            or not isfinite(sse) or sse <= 0 or type(size) is not int or size <= 0):
        raise ValueError('Require rank-six parameters, positive SSE and sample size')
    ls, lv = np.linalg.cholesky(cs), np.linalg.cholesky(cv)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed_entropy)))
    qs = rng.chisquare(SELECTION_DEGREES, size=size)
    qv = rng.chisquare(VALIDATION_DEGREES, size=size)
    zs = rng.standard_normal((size, 6))
    zv = rng.standard_normal((size, 6))
    sigma = np.sqrt(sse/qs)
    theta = beta+sigma[:, None]*(zs@ls.T)
    return {'beta_theta': theta, 'beta_v': theta+sigma[:, None]*(zv@lv.T),
            'sigma': sigma, 'sigmahat_v': sigma*np.sqrt(qv/VALIDATION_DEGREES)}


def score_portfolios(prepared, features, offsets, scales, margins, joint_draws,
                     portfolios, rho=F(9, 10)):
    """Evaluate the joint event; V is evaluated only on the candidate union.

    Physical and validation risk signs use binary64 working-model arithmetic.
    Reference optima, retained HVs and the quality comparison use exact integers.
    """
    phi, offsets, scales, margins = (np.asarray(v, dtype=float) for v in (features, offsets, scales, margins))
    theta, beta_v, sigma, sigmahat = (np.asarray(joint_draws[k], dtype=float)
                                    for k in ('beta_theta', 'beta_v', 'sigma', 'sigmahat_v'))
    n, m, rho = len(prepared.coordinates), len(theta), F(rho)
    portfolios = tuple(tuple(keys) for keys in portfolios)
    if (phi.shape != (n, 6) or any(x.shape != (n,) for x in (offsets, scales, margins))
            or theta.shape != (m, 6) or beta_v.shape != (m, 6)
            or sigma.shape != (m,) or sigmahat.shape != (m,) or not m or not 0 < rho <= 1
            or not 1 <= len(portfolios) <= 8
            or any(len(keys) > 3 or len(set(keys)) != len(keys)
                   or any(type(k) is not int or not 0 <= k < n for k in keys) for keys in portfolios)):
        raise ValueError('Require aligned shared draws and at most eight capacity-three portfolios')
    physical_risk = theta@phi.T
    physical_risk += offsets
    physical_risk += sigma[:, None]*(float(Z_HIGH)*scales)
    feasible = physical_risk <= 0
    del physical_risk
    references = prepared.reference_hv(feasible)
    union = sorted(set().union(*map(set, portfolios)))
    local = {key: i for i, key in enumerate(union)}
    validation_risk = beta_v@phi[union].T
    validation_risk += offsets[union]
    validation_risk += sigmahat[:, None]*margins[union]
    accepted = validation_risk <= 0
    threshold = np.array([(rho.numerator*int(value)+rho.denominator-1)//rho.denominator
                          for value in references], dtype=np.int64)
    shape = (m, len(portfolios))
    masks, hv = np.zeros(shape, dtype=np.int64), np.zeros(shape, dtype=np.int64)
    empty, unsafe, success = (np.zeros(shape, dtype=bool) for _ in range(3))
    summaries = []
    for j, keys in enumerate(portfolios):
        retained = accepted[:, [local[k] for k in keys]]
        masks[:, j] = retained@(1 << np.arange(len(keys), dtype=np.int64))
        hv[:, j] = prepared.pattern_areas(keys)[masks[:, j]]
        empty[:, j] = ~retained.any(axis=1)
        unsafe[:, j] = (retained & ~feasible[:, list(keys)]).any(axis=1)
        success[:, j] = (references > 0) & ~empty[:, j] & ~unsafe[:, j] & (hv[:, j] >= threshold)
        summaries.append({'joint_success_count': int(success[:, j].sum()),
                          'empty_count': int(empty[:, j].sum()),
                          'unsafe_retention_count': int(unsafe[:, j].sum()),
                          'acceptance_pattern_counts': np.bincount(masks[:, j], minlength=1 << len(keys)).tolist()})
    return {'joint_success': success, 'unsafe_retention': unsafe, 'empty': empty,
            'reference_hv_numerators': references, 'area_denominator': prepared.area_denominator,
            'union_keys': union, 'candidate_masks': masks, 'candidate_hv_numerators': hv,
            'reference_zero_count': int((references == 0).sum()), 'portfolio_summaries': summaries,
            'counts': {'physical_risk_calculations': m*n, 'validation_risk_calculations': m*len(union),
                       'reference_HV_optimizations': m}}
