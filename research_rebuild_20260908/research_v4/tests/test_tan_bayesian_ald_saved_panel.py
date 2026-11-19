import json

import numpy as np

from research_v4 import diagnose_tan_bayesian_ald_saved_panel as panel


def test_predict_state_uses_only_prefix_g_and_public_designs(monkeypatch):
    tmp_path = panel.OUTPUT / "test_prefix_fixture"
    tmp_path.mkdir(parents=True, exist_ok=True)
    designs = tuple((index % 101, 0, 0, 0, 0) for index in range(129))
    protocol = {"problem": "RZDT1", "source_seed": 17,
                "regime": panel.REGIME, "source_rule": "feasible",
                "source": str(tmp_path / "original")}
    (tmp_path / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
    (tmp_path / "original").mkdir(exist_ok=True)
    with (tmp_path / "original" / "events.jsonl").open("w", encoding="utf-8") as stream:
        for index, design in enumerate(designs):
            stream.write(json.dumps({"event": "decision", "calls_before": index,
                                     "design": design}) + "\n")
            if index < 128:
                stream.write("past source response is deliberately not JSON\n")
        stream.write("future source events must never be read\n")
    with (tmp_path / "responses.jsonl").open("w", encoding="utf-8") as stream:
        for index in range(128):
            stream.write(json.dumps({"call": index + 1,
                                     "design": designs[index],
                                     "response": [0., 0., index / 100.]}) + "\n")
        stream.write("future response must never be parsed at prediction time\n")
    monkeypatch.setattr(panel, "arm_dir", lambda problem, seed: tmp_path)
    monkeypatch.setattr(panel, "sample_mass_hmc", lambda *args, **kwargs:
                        (np.zeros((2, 17)), {"numerical_rejections": 0}))
    monkeypatch.setattr(panel, "_diagnostics", lambda chains: {"checked": True})
    monkeypatch.setattr(
        panel.TanTailShapeStandardizedBenchmark, "chance_margin",
        lambda *args: (_ for _ in ()).throw(AssertionError("truth accessed")))
    monkeypatch.setattr(
        panel.TanTailShapeStandardizedBenchmark, "violation_probability",
        lambda *args: (_ for _ in ()).throw(AssertionError("truth accessed")))

    result = panel._predict_state("RZDT1", 17, 128)

    assert result["next_action"]["design"] == list(designs[128])
    assert len(result["full_first_axis_front_slice"]) == 101
    assert len(result["chains"]) == 4
    (tmp_path / "original" / "events.jsonl").unlink()
    (tmp_path / "original").rmdir()
    (tmp_path / "protocol.json").unlink()
    (tmp_path / "responses.jsonl").unlink()
    tmp_path.rmdir()


def test_score_bookkeeping_for_both_fixed_posterior_decisions():
    points = [
        {"mean_quantile_95": -0.1, "true_quantile_95": -0.2,
         "mean_event_probability": .04, "true_event_probability": .03,
         "posterior_feasibility_probability": .96, "true_feasible": True,
         "true_probability_expected_brier": .03 * .96**2 + .97 * .04**2},
        {"mean_quantile_95": .03, "true_quantile_95": .08,
         "mean_event_probability": .07, "true_event_probability": .20,
         "posterior_feasibility_probability": .6, "true_feasible": False,
         "true_probability_expected_brier": .20 * .93**2 + .80 * .07**2},
    ]

    result = panel._aggregate(points, realized_events=[0, 1])

    np.testing.assert_allclose(result["quantile_95_mae"], .075, rtol=0, atol=1e-12)
    assert result["posterior_at_least_0.5"]["false_acceptance"] == 1
    assert result["posterior_at_least_0.5"]["severe_false_acceptance"] == 1
    assert result["posterior_at_least_0.95"]["accepted"] == 1
    assert result["posterior_at_least_0.95"]["true_feasible_coverage"] == 1
    np.testing.assert_allclose(result["realized_next_event_brier"],
                               (.04**2 + .93**2) / 2)
