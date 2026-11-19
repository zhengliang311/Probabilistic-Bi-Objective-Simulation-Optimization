"""Optional independent terminal verification with explicitly costed repeats.

This module applies only when unique designs are required inside optimization
and additional independent same-design validation trajectories are permitted.
It is not a strict no-repetition algorithm. No truth probabilities enter it.
"""
from fractions import Fraction
from functools import lru_cache
import math
import numbers
from scipy.special import betaincinv


def _integer(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def _probability(value, name):
    result = Fraction(str(value))
    if not 0 < result < 1:
        raise ValueError(f"{name} must be strictly between zero and one")
    return result


def clopper_pearson_lower(successes, trials, tail_probability):
    """One-sided lower confidence endpoint; float value is for reporting."""
    n = _integer(trials, "trials", 1)
    s = _integer(successes, "successes")
    if s > n:
        raise ValueError("successes cannot exceed trials")
    a = _probability(tail_probability, "tail_probability")
    return 0.0 if s == 0 else float(betaincinv(s, n - s + 1, float(a)))


@lru_cache(maxsize=4096)
def _binomial_upper_tail_fraction(s, n, probability):
    numerator, denominator = probability.numerator, probability.denominator
    total = sum(math.comb(n, k) * numerator ** k * (denominator - numerator) ** (n - k)
                for k in range(s, n + 1))
    return Fraction(total, denominator ** n)


def exact_acceptance(successes, trials, minimum_probability=.9, delta=.05, capacity=3):
    """Exact integer comparison equivalent to L_CP >= minimum_probability.

    Decimal thresholds are interpreted as exact rational numbers, e.g. 0.9=9/10
    and 0.05/3=1/60. The beta inverse is not used for the acceptance decision.
    """
    n = _integer(trials, "trials", 1)
    s = _integer(successes, "successes")
    q = _integer(capacity, "capacity", 1)
    if s > n:
        raise ValueError("successes cannot exceed trials")
    p0 = _probability(minimum_probability, "minimum_probability")
    a = _probability(delta, "delta") / q
    tail = _binomial_upper_tail_fraction(s, n, p0)
    return bool(tail <= a)


def verify_frozen_recommendations(original_indices, draw, *, replications=120,
                                  threshold=0.0, minimum_probability=.9,
                                  delta=.05, capacity=3, record=None):
    """Validate only a frozen list. ``draw(index, replicate)`` yields raw G.

    All n replicates are attempted at every original design. Failed calls are
    charged and conservatively counted as unsuccessful events, without retries.
    No replacements, new candidates, model fitting, or oracle access are allowed.
    ``record`` can durably record each raw result; it receives no true probability.
    """
    n = _integer(replications, "replications", 1)
    q = _integer(capacity, "capacity", 1)
    p0 = _probability(minimum_probability, "minimum_probability")
    d = _probability(delta, "delta")
    if not math.isfinite(threshold):
        raise ValueError("threshold must be finite")
    indices = [_integer(i, "design index") for i in original_indices]
    if len(indices) > q or len(set(indices)) != len(indices):
        raise ValueError("original recommendations must be unique and obey the frozen capacity")
    panels, retained = [], []
    for index in indices:
        successes = failed = 0
        for replicate in range(n):
            raw = None
            try:
                raw = float(draw(index, replicate))
                if not math.isfinite(raw):
                    raise ValueError("nonfinite external raw response")
                event = int(raw <= threshold)
                status, reason = "completed", None
            except Exception as error:
                raw, event, status, reason = None, 0, "failed", type(error).__name__
                failed += 1
            successes += event
            if record is not None:
                record({"design_index": index, "replicate": replicate,
                        "raw_response": raw, "event": event, "status": status,
                        "failure_reason": reason, "charged_raw_trajectory_calls": 1})
        accepted = exact_acceptance(successes, n, p0, d, q)
        lower = clopper_pearson_lower(successes, n, d / q)
        panels.append({"design_index": index, "trials": n, "successes": successes,
                       "failed_calls": failed, "clopper_pearson_lower_reported": lower,
                       "accepted_by_exact_binomial_tail_comparison": accepted})
        if accepted:
            retained.append(index)
    return {"original_recommended_indices": indices,
            "verified_recommended_indices": retained, "verification_panels": panels,
            "original_capacity": q, "replications_per_original_design": n,
            "minimum_probability": float(p0), "delta_per_original_run": float(d),
            "tail_probability_per_original_slot": str(d / q),
            "external_raw_trajectory_calls": n * len(indices),
            "failed_external_calls": sum(panel["failed_calls"] for panel in panels),
            "verification_abstained": len(retained) == 0,
            "original_recommendation_unchanged": True, "no_replacement_or_refitting": True,
            "regime": "unique_designs_within_optimization_plus_independent_costed_external_repeats",
            "validity": "per_original_run_simultaneous_frequentist_validation_under_independent_event_sampling",
            "study_wide_familywise_guarantee": False}
