"""Recommendations from a fixed-design radial simultaneous upper confidence band."""
from __future__ import annotations

from fractions import Fraction as F
from math import ceil, floor

from .budget_hypervolume import optimal_hypervolume
from .certified_numeric import Interval
from .regression_information import (
    DEFAULT_QUANTUM, Z_PLUS, RegressionPublicProblem, _exact,
)


def prepare_margins(public, h_exact, critical):
    """Enclose z_plus*s_x + critical*sqrt(h_x) using public geometry only."""
    critical = _exact(critical)
    h = tuple(_exact(value) for value in h_exact)
    if (not isinstance(public, RegressionPublicProblem) or public.rank != 6
            or len(h) != len(public.features) or any(value <= 0 for value in h)
            or critical <= 0):
        raise ValueError('Require the rank-six public model, positive h values and critical value')
    return tuple(Interval.point(Z_PLUS * scale) + critical * Interval.point(value).sqrt()
                 for scale, value in zip(public.scales, h))


def recommend_from_snapshot(public, snapshot, margins, *, degrees=3119,
                            quantum=DEFAULT_QUANTUM):
    """Select a capacity-constrained maximum-hypervolume accepted portfolio.

    Both numeric grids enclose the same upper confidence band expression U_x;
    the lower grid is not a confidence lower bound for the physical risk.
    A design is accepted only when the outward upper endpoint is nonpositive.
    """
    quantum = _exact(quantum)
    estimates = tuple(snapshot['coefficient_intervals'])
    sse = snapshot['sse']
    margins = tuple(margins)
    if (not isinstance(public, RegressionPublicProblem) or public.rank != 6
            or type(degrees) is not int or degrees != 3119 or quantum <= 0
            or len(estimates) != 6 or len(margins) != len(public.features)
            or not all(isinstance(x, Interval) for x in (*estimates, sse, *margins))
            or sse.lo < 0 or any(x.lo < 0 for x in margins)):
        raise ValueError('Require six interval coefficients, nonnegative SSE/margins and df=3119')
    record = lambda value: [str(value.lo), str(value.hi)]
    result = {
        'regression_rank': 6, 'budget': degrees + 6, 'degrees': degrees,
        'public_identity': public.public_identity,
        'coefficient_estimate_intervals': [record(x) for x in estimates],
        'sse_interval': record(sse), 'variance_estimate_interval': record(sse / degrees),
        'risk_quantum_exact': str(quantum),
        'recommended_keys': [], 'accepted_keys': [], 'hypervolume_exact': '0',
        'upper_risk_grid': [], 'lower_risk_grid': [],
        'empty_parameter_intersection': False, 'numerical_abstention': False,
        'ambiguous_numeric_designs_abstained': 0,
        'risk_definition': 'U_x = offset_x + phi_x^T b_hat + (z_plus*s_x + u*sqrt(h_x))*sqrt(SSE/3119)',
        'lower_scope': 'outward numerical lower enclosure of U_x, not a physical-risk confidence lower bound',
        'statistical_scope': 'fixed-design rank-six Gaussian model with known relative scales and a prespecified calibrated radial critical value',
        'new_simulator_calls': 0, 'saved_response_records_read': 0,
        'statistics_recomputed': False,
    }
    if sse.lo <= 0:
        result.update(numerical_abstention=True, status='sse_interval_not_strictly_positive',
                      upper_risk_grid_status='numerical_abstention_no_grid')
        return result
    noise_scale = (sse / degrees).sqrt()
    result['noise_scale_estimate_interval'] = record(noise_scale)
    accepted = []
    for key, (phi, offset, margin) in enumerate(zip(public.features, public.offsets, margins)):
        mean = sum((x * b for x, b in zip(phi, estimates)), Interval.point(offset))
        risk = mean + margin * noise_scale
        upper, lower = ceil(F(risk.hi) / quantum), floor(F(risk.lo) / quantum)
        result['upper_risk_grid'].append(upper)
        result['lower_risk_grid'].append(lower)
        if upper <= 0:
            accepted.append(key)
        elif risk.lo <= 0:
            result['ambiguous_numeric_designs_abstained'] += 1
    hv, selected = optimal_hypervolume(public.objectives, accepted, public.capacity)
    if accepted and not selected:
        selected = (accepted[0],)
    result.update(accepted_keys=accepted, recommended_keys=list(selected),
                  hypervolume_exact=str(hv), status='complete_risk_bounds',
                  upper_risk_grid_status='full_domain')
    return result
