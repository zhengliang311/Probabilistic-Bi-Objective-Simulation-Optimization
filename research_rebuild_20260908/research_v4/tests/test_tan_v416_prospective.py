"""Contract checks for the fresh-response, equal-call Tan comparison."""

import json
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_v416_prospective as pilot
from research_v4.candidates import CandidateProposal
from research_v4.tan_stress_benchmarks import TanStressBenchmark


@contextmanager
def _test_root():
    output = Path(__file__).resolve().parents[2] / "outputs"
    path = output / f"_v416_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        target = path.resolve()
        if output.resolve() not in target.parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(target)


def test_fresh_geometry_panel_and_response_stream_roles():
    geometry = pilot._geometry("RZDT5", 2026100415)
    initial = [tuple(point) for point in geometry["initial_designs"]]
    schedule = [tuple(point) for point in geometry["schedule"]]
    panel = [tuple(point) for point in geometry["panel"]]
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain
    axis = set(pilot._public_axis(domain))
    assert len(initial) == len(set(initial)) == 16
    assert len(schedule) == 128
    assert set(Counter(schedule).values()) == {8}
    assert len(panel) == len(set(panel)) == 256
    assert not set(panel) & (set(initial) | axis)
    draws = [pilot.response_rng("RZDT5", 2026100415, code, 129)
             .standard_normal(4).tolist() for code in (0, 1, 2)]
    assert len({tuple(row) for row in draws}) == 3
    assert draws[1] == pilot.response_rng("RZDT5", 2026100415, 1, 129).standard_normal(4).tolist()


def test_fixed_eight_uses_new_p0_design_and_g0_candidate_config(monkeypatch):
    domain = TanStressBenchmark("RZDT1", "heteroscedastic_gaussian").domain
    known = (0, 0, 0, 0, 0)
    fresh = (1, 0, 0, 0, 0)

    class Risk:
        def predict(self, x):
            return {"probability": np.full(len(x), .02)}

    monkeypatch.setattr(pilot, "_fit_fixed_models", lambda rows, domain: (
        (known,), np.array([[.2, .3]]), np.array([0.]),
        (object(), object()), Risk(), {"converged": True}))

    def candidates(domain, designs, means, risks, objectives, g0, rng, **kw):
        assert designs == (known,) and isinstance(g0, Risk)
        assert (kw["candidate_rule"], kw["origin_rule"], kw["weight_rule"],
                kw["n_paths"], kw["n_global"], kw["n_guided"]) == (
                    "coordinate", "sample_min", "standard", 4, 64, 192)
        return CandidateProposal((known, fresh),
                                 np.asarray([domain.normalize(point)
                                             for point in (known, fresh)]),
                                 np.array([1]), fresh, {"pool_size": 2})

    monkeypatch.setattr(pilot, "propose_candidates", candidates)
    record = pilot._fixed_decision([], domain, (1.1, 1.1),
                                   "RZDT1", 2026100415, 129)
    assert record["selected_design"] == list(fresh)
    assert record["selected_type"] == "new"
    assert (record["batch_start_call"], record["batch_end_call"]) == (129, 136)


def test_unresolved_physical_attempt_is_not_replayed():
    class FailingBenchmark:
        domain = TanStressBenchmark("RZDT1", "heteroscedastic_gaussian").domain

        def __init__(self):
            self.calls = 0

        def make_simulator(self, rng):
            def simulate(design):
                self.calls += 1
                raise RuntimeError("failed physical response")
            return simulate

    with _test_root() as root:
        benchmark = FailingBenchmark()
        folder = root / "sequential"
        design = (0, 0, 0, 0, 0)
        with pytest.raises(RuntimeError, match="failed physical response"):
            pilot._physical_response(folder, benchmark, "RZDT1", 2026100415,
                                     "sequential", 129, design)
        assert (folder / "pending_129.json").exists()
        with pytest.raises(RuntimeError, match="unresolved physical attempt"):
            pilot._physical_response(folder, benchmark, "RZDT1", 2026100415,
                                     "sequential", 129, design)
        assert benchmark.calls == 1


def test_batch_choice_and_query_prediction_precede_first_response(monkeypatch):
    with _test_root() as root:
        pilot.prepare(root, problem="RZDT1", geometry_seed=2026100415)
        folder = pilot.block_dir("RZDT1", 2026100415, root)
        geometry = pilot._read(folder / "geometry.json")
        shared = folder / "shared"
        shared.mkdir()
        with (shared / "responses.jsonl").open("w", encoding="utf-8") as out:
            for call, design in enumerate(geometry["schedule"], 1):
                out.write(json.dumps({"call": call, "design": design,
                                      "response": [.1, .2, -.1]}) + "\n")
        fixed = next(point for point in pilot._public_axis(
            TanStressBenchmark("RZDT1", "heteroscedastic_gaussian").domain)
            if list(point) not in geometry["initial_designs"])
        calls = []

        def sequential(rows, domain, reference, policy, **kw):
            assert len(rows) == 128 + len([x for x in calls if x[0] == "sequential"])
            return {"policy": "G0", "calls_before": len(rows),
                    "selected_design": geometry["initial_designs"][0],
                    "selected_type": "repeat", "settings": vars(pilot.SETTINGS)}

        def fixed_choice(rows, domain, reference, problem, seed, call):
            return {"arm": "fixed8", "calls_before": len(rows),
                    "batch_end_call": call+7, "selected_design": list(fixed),
                    "selected_type": "new"}

        def shadow(path, rows, domain, problem, seed, arm, designs, **kw):
            pilot._write_new(path, {"training_responses": len(rows),
                                    "phase": kw["phase"], "arm": arm,
                                    "selected_design": kw.get("selected_design")})

        def physical(path, benchmark, problem, seed, arm, call, design, **kw):
            decision_call = call if arm == "sequential" else 129
            assert (folder / arm / f"decision_{decision_call}.json").exists()
            assert (folder / arm / f"shadow_{decision_call}.json").exists()
            calls.append((arm, call, tuple(design)))
            pilot._write_new(folder / arm / f"response_{call}.json",
                             {"call": call, "design": list(design),
                              "response": [.1, .2, -.1],
                              "response_stream": pilot.RESPONSE_STREAM,
                              "physical_code": pilot.ARM_CODES[arm]})

        monkeypatch.setattr(pilot, "choose_next_action", sequential)
        monkeypatch.setattr(pilot, "_fixed_decision", fixed_choice)
        monkeypatch.setattr(pilot, "_save_shadow", shadow)
        monkeypatch.setattr(pilot, "_physical_response", physical)
        result = pilot.run_continuations(root, stop=136,
                                         problem="RZDT1", geometry_seed=2026100415)
        assert result["physical_calls_in_selected_blocks"] == 144
        assert [call for arm, call, _ in calls if arm == "sequential"] == list(range(129, 137))
        assert [call for arm, call, _ in calls if arm == "fixed8"] == list(range(129, 137))
        assert len({design for arm, _, design in calls if arm == "fixed8"}) == 1
        assert sorted(path.name for path in (folder / "fixed8").glob("decision_*.json")) == [
            "decision_129.json"]
