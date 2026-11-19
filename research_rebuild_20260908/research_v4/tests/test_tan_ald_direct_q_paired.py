"""Strict-prefix and target-matching contracts for the paired direct q95 replay."""

from types import SimpleNamespace

import numpy as np
import pytest

from research_v4 import compare_tan_ald_direct_q as comparison


def test_direct_prediction_uses_only_saved_prefix_and_fixed_targets(monkeypatch):
    domain = comparison.TanTailShapeStandardizedBenchmark("RZDT1").domain
    old = (0, 0, 0, 0, 0)
    new = (1, 0, 0, 0, 0)
    designs = (old,) * 128 + (new,)
    front = [(i, 0, 0, 0, 0) for i in domain.levels[0]]
    state = {"problem": "RZDT1", "source_seed": 17,
             "checkpoint": 128, "source": "saved-source",
             "next_action": {"design": list(new)},
             "full_first_axis_front_slice": [
                 {"design": list(d)} for d in front]}
    monkeypatch.setattr(comparison, "_read", lambda path: {
        "problem": "RZDT1", "source_seed": 17, "source": "decisions"})
    monkeypatch.setattr(comparison, "_source_decision_prefix",
                        lambda source, current_domain, checkpoint: designs)
    monkeypatch.setattr(comparison, "_prefix_g",
                        lambda path, fixed, checkpoint: np.arange(128, dtype=float))
    monkeypatch.setattr(
        comparison.TanTailShapeStandardizedBenchmark, "chance_margin",
        lambda *args: pytest.fail("analytic truth used during prediction"))
    monkeypatch.setattr(
        comparison.TanTailShapeStandardizedBenchmark, "violation_probability",
        lambda *args: pytest.fail("analytic truth used during prediction"))

    def fitted(x, observed_designs, g, *, penalty):
        assert len(x) == len(observed_designs) == len(g) == 128
        assert observed_designs == designs[:128]
        assert penalty == .001
        return SimpleNamespace(
            diagnostics={"training_responses": 128},
            predict=lambda query: {"quantile_95": np.arange(len(query))})

    monkeypatch.setattr(comparison, "fit_direct_g_quantile_95", fitted)
    result = comparison._predict_state(state)
    assert result["next_action"]["direct_quantile_95"] == 0.
    assert len(result["full_first_axis_front_slice"]) == len(front)


def test_scoring_rejects_mismatched_target_order():
    identity = {"problem": "RZDT1", "source_seed": 17, "checkpoint": 128}
    direct = {**identity, "next_action": {"design": [0],
                                        "direct_quantile_95": 0.},
              "full_first_axis_front_slice": []}
    paired = {**identity, "next_action": {"design": [1], "models": {}},
              "full_first_axis_front_slice": []}
    with pytest.raises(ValueError, match="designs differ"):
        comparison._match([direct], [paired])
