"""Selection-only prediction and independent validation of at most three points.

Margins already contain the physical Gaussian quantile term and the calibrated
validation penalty.  Neither function receives truth or reads observations.
"""
from __future__ import annotations

from .budget_hypervolume import optimal_hypervolume
from .certified_numeric import Interval
from .continuous_quality_bounds import _hv
from .regression_information import RegressionPublicProblem

SELECTION_DEGREES = 776
VALIDATION_DEGREES = 2337


def _record(value):
    return [str(value.lo), str(value.hi)]


def _risks(public, snapshot, margins, keys, degrees):
    if not isinstance(public, RegressionPublicProblem) or public.rank != 6:
        raise ValueError('Require the public rank-six regression model')
    estimates, sse = tuple(snapshot['coefficient_intervals']), snapshot['sse']
    if (len(estimates) != 6 or not all(isinstance(x, Interval) for x in estimates)
            or not isinstance(sse, Interval) or sse.lo < 0
            or len(margins) != len(public.features)
            or any(not isinstance(margins[k], Interval) or margins[k].lo < 0 for k in keys)):
        raise ValueError('Require six interval coefficients, nonnegative SSE and prepared margins')
    result = {'degrees': degrees, 'sse_interval': _record(sse),
              'noise_scale_estimate_interval': None, 'status': 'complete',
              'numerical_abstention': False, 'empty_parameter_intersection': False,
              'ambiguous_numeric_designs_abstained': 0, 'risk_evaluations': 0}
    if sse.lo <= 0:
        result.update(status='sse_interval_not_strictly_positive', numerical_abstention=True)
        return {}, result
    scale = (sse / degrees).sqrt()
    result['noise_scale_estimate_interval'] = _record(scale)
    risks = {}
    for key in keys:
        mean = sum((x * b for x, b in zip(public.features[key], estimates)),
                   Interval.point(public.offsets[key]))
        risks[key] = mean + scale * margins[key]
    result['risk_evaluations'] = len(risks)
    result['ambiguous_numeric_designs_abstained'] = sum(r.lo <= 0 < r.hi for r in risks.values())
    return risks, result


def select_portfolio(public, snapshot, margins):
    """Predict eligibility using selection statistics; this is not a safety bound."""
    risks, result = _risks(public, snapshot, margins, range(len(public.features)), SELECTION_DEGREES)
    eligible = [key for key, risk in risks.items() if risk.hi <= 0]
    hv, selected = optimal_hypervolume(public.objectives, eligible, public.capacity)
    result.update(selected_keys=list(selected), eligible_count=len(eligible),
                  predicted_risk_by_key={str(k): _record(risks[k]) for k in selected},
                  hypervolume_exact=str(hv))
    if not selected and not result['numerical_abstention']:
        result['status'] = 'empty_selection'
    return result


def validate_portfolio(public, snapshot, margins, selected_keys):
    """Check only the independently selected points and retain their certified subset."""
    keys = tuple(selected_keys)
    if (len(keys) > public.capacity or len(set(keys)) != len(keys)
            or any(type(k) is not int or not 0 <= k < len(public.features) for k in keys)):
        raise ValueError('Preselected keys must be distinct valid indices within capacity')
    risks, result = _risks(public, snapshot, margins, keys, VALIDATION_DEGREES)
    accepted = [key for key in keys if key in risks and risks[key].hi <= 0]
    result.update(selected_keys=list(keys), recommended_keys=accepted,
                  accepted_keys=list(accepted), deleted_keys=[k for k in keys if k not in accepted],
                  upper_risk_by_key={str(k): str(r.hi) for k, r in risks.items()},
                  risk_intervals_by_key={str(k): _record(r) for k, r in risks.items()},
                  hypervolume_exact=str(_hv(public.objectives, accepted)))
    if not result['numerical_abstention']:
        result['status'] = ('empty_preselected_portfolio' if not keys else
                            'empty_validated_portfolio' if not accepted else 'complete')
    return result
