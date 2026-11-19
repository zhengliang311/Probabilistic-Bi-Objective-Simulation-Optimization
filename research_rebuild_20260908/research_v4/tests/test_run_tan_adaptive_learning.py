"""Response identity is checked before a saved vector enters policy history."""

from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
from uuid import uuid4

import pytest

from research_v4.discrete import DiscreteDomain
from research_v4 import run_tan_adaptive_first_responses as first
from research_v4 import run_tan_adaptive_learning as runner
from research_v4.adaptive_b_g0_step import AdaptiveStepSettings
from research_v4.run_tan_adaptive_learning import _validated_pair


def test_policy_history_rejects_wrong_design_and_policy_response():
    domain = DiscreteDomain((range(3), range(2)))
    decision = {"policy": "G0", "calls_before": 129, "learning_step": 2,
                "response_stream": 20260930, "selected_design": [2, 1],
                "selected_pool_index": 1, "candidate_pool": [[0, 0], [2, 1]]}
    response = {"policy": "G0", "call": 130, "design": [2, 1],
                "response": [.1, .2, -.3], "response_stream": 20260930,
                "policy_code": 2}
    assert _validated_pair(decision, response, "G0", 130, domain) == {
        "call": 130, "design": [2, 1], "response": [.1, .2, -.3]}
    wrong_design = deepcopy(response)
    wrong_design["design"] = [0, 0]
    with pytest.raises(ValueError, match="differs"):
        _validated_pair(decision, wrong_design, "G0", 130, domain)
    wrong_policy = deepcopy(response)
    wrong_policy["policy_code"] = 1
    with pytest.raises(ValueError, match="differs"):
        _validated_pair(decision, wrong_policy, "G0", 130, domain)


def test_pair_resume_uses_own_history_and_stops_on_pending(monkeypatch):
    arm = (Path(__file__).resolve().parents[2] / "outputs" /
           "tan_adaptive_continuation_tests" / uuid4().hex / "arm")

    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    source = arm.parent / "source"
    write(source / "protocol.json", {"reference": [1.1, 1.1]})
    write(arm / "shared/protocol.json", {"problem": "RZDT1", "arm_seed": 2026092713,
                                         "response_stream": 20260930, "source": str(source)})
    write(arm / "shared/summary.json", {"completed": 128, "attempted": 128})
    designs = [[(call-1)//8] for call in range(1, 129)]
    write(arm / "shared/initial_designs.json", {"designs": designs})
    with (arm / "shared/responses.jsonl").open("w", encoding="utf-8") as stream:
        for call, design in enumerate(designs, 1):
            stream.write(json.dumps({"call": call, "design": design,
                                     "response": [0., 0., -.1]}) + "\n")
    settings = asdict(AdaptiveStepSettings())
    for policy, code, first_response in (("B", 1, [1., 2., -.1]),
                                         ("G0", 2, [3., 4., -.2])):
        write(arm / policy / "decision_129.json", {
            "policy": policy, "calls_before": 128, "learning_step": 1,
            "response_stream": 20260930, "arm_seed": 2026092713,
            "settings": settings, "candidate_pool": [[0]],
            "selected_pool_index": 0, "selected_design": [0]})
        write(arm / policy / "response_129.json", {
            "policy": policy, "call": 129, "design": [0],
            "response": first_response, "response_stream": 20260930,
            "policy_code": code})

    choices, physical = [], []

    def choose(rows, domain, reference, policy, **kwargs):
        assert len(rows) == 129
        assert rows[-1]["response"][0] == (1. if policy == "B" else 3.)
        choices.append(policy)
        return {"policy": policy, "calls_before": 129, "learning_step": 2,
                "response_stream": 20260930, "arm_seed": 2026092713,
                "settings": settings, "candidate_pool": [[16]],
                "selected_pool_index": 0, "selected_design": [16]}

    class Benchmark:
        domain = DiscreteDomain((range(17),))

        def __init__(self, *args):
            pass

        def make_simulator(self, rng):
            def simulate(design):
                assert (arm / "B/decision_130.json").exists()
                assert (arm / "G0/decision_130.json").exists()
                physical.append(tuple(design))
                return (1., 2., -.1)
            return simulate

    monkeypatch.setattr(runner, "TanStressBenchmark", Benchmark)
    monkeypatch.setattr(first, "TanStressBenchmark", Benchmark)
    monkeypatch.setattr(runner, "choose_next_action", choose)
    result = runner.run_adaptive_steps(arm, "RZDT1", 2026092713, stop=130)
    assert choices == ["B", "G0"]
    assert physical == [(16,), (16,)]
    assert result["physical_calls"] == 132
    assert runner.run_adaptive_steps(arm, "RZDT1", 2026092713, stop=130) == result
    assert physical == [(16,), (16,)]
    first_decision = arm / "B/decision_130.json"
    original = first_decision.read_text(encoding="utf-8")
    first_decision.unlink()
    with pytest.raises(ValueError, match="without its pre-response decision"):
        runner.prepare_pair(arm, "RZDT1", 2026092713, 130)
    first_decision.write_text(original, encoding="utf-8")
    write(arm / "B/pending_131.json", {"call": 131})
    with pytest.raises(RuntimeError, match="unresolved"):
        runner.run_adaptive_steps(arm, "RZDT1", 2026092713, stop=131)
    assert not (arm / "G0/decision_131.json").exists()
