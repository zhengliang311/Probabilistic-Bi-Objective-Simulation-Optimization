"""Temporary response-free Akaike-weight variant of the B2K hybrid probe."""

from __future__ import annotations

import math

import numpy as np

import b2k_hybrid_aggregation_probe as hybrid


_FIT_BIC = hybrid.fit_hybrid


def fit_aic(fixture):
    result = _FIT_BIC(fixture)
    if not result["pass"]:
        return result
    models = result["models"]
    criteria = np.asarray([
        2.0 * model["objective"] + 2.0 * model["effective_df"]
        for model in models
    ], dtype=np.float64)
    minimum = float(np.min(criteria))
    raw = np.exp(-0.5 * (criteria - minimum))
    weights = raw / float(np.sum(raw))
    gamma = np.zeros_like(result["gamma"])
    for model, criterion, weight in zip(models, criteria, weights):
        model["criterion"] = float(criterion)
        model["weight"] = float(weight)
        gamma += float(weight) * model["gamma"]
    entropy = -float(np.sum(weights * np.log(weights)))
    result.update({
        "gamma": np.ascontiguousarray(gamma),
        "maximum_weight": float(np.max(weights)),
        "full_b2j_weight": float(models[0]["weight"]),
        "effective_model_count": float(math.exp(entropy)),
    })
    return result


if __name__ == "__main__":
    hybrid.low_dimensional.penalty_level = (
        lambda row_count, variance_width: 0.0)
    hybrid.fit_hybrid = fit_aic
    hybrid.main()
