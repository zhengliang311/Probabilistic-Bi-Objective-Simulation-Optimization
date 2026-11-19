"""The next response must follow its saved strict-prefix prediction."""

from pathlib import Path
from uuid import uuid4

from research_v4 import confirm_tan_gaussian_safety_fresh as fresh


def test_next_responses_follow_predictions_and_count_full_vectors(monkeypatch):
    output = (Path(__file__).resolve().parents[2] / "outputs" /
              f"test_confirm_gaussian_fresh_{uuid4().hex}")
    arm_dir = fresh._arm_dir(output, "RZDT1", 7, "heteroscedastic_gaussian")
    calls = []

    class Benchmark:
        domain = type("Domain", (), {"levels": (range(2),)})()

        def make_simulator(self, rng):
            def simulate(design):
                call = len(calls) + 1
                if call == 129:
                    assert (arm_dir / "D128.json").exists()
                    assert not (arm_dir / "D192.json").exists()
                if call == 193:
                    assert (arm_dir / "D192.json").exists()
                calls.append(call)
                return (float(call), float(call + 1), float(call - 100))
            return simulate

    def fake_forecast(rows, designs, checkpoint, benchmark):
        assert len(rows) == checkpoint
        assert len(calls) == checkpoint
        return {"checkpoint": checkpoint, "training_responses": checkpoint,
                "next_call": checkpoint + 1,
                "next_action": {"design": list(designs[checkpoint])},
                "full_first_axis_front_slice": []}

    monkeypatch.setattr(fresh, "_benchmark", lambda problem, regime: Benchmark())
    monkeypatch.setattr(fresh, "_source_from_manifest", lambda *args: Path("fixed"))
    monkeypatch.setattr(fresh, "_fixed_designs", lambda *args: ((0, 0, 0, 0, 0),) * 193)
    monkeypatch.setattr(fresh, "_forecast_state", fake_forecast)

    summary = fresh.run_arm("RZDT1", 7, "heteroscedastic_gaussian", output)
    assert summary["completed_physical_responses"] == 193
    assert summary["failed_calls"] == 0
    assert calls == list(range(1, 194))
    assert len((arm_dir / "responses.jsonl").read_text().splitlines()) == 193
    fresh.run_arm("RZDT1", 7, "heteroscedastic_gaussian", output)
    assert len(calls) == 193
