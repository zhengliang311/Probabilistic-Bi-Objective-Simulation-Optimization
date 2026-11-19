"""The staged fresh comparison reuses its pilot and fixes the response stream."""

import json
from types import SimpleNamespace

from research_v4 import run_tan_stress_tail_fresh as fresh


def test_pilot_and_completion_use_one_arm_path_and_exact_budget(monkeypatch):
    pairs = [{"problem": problem, "seed": seed}
             for problem in ("RZDT1", "RZDT2", "RZDT5")
             for seed in (2026092713, 2026092714)]
    monkeypatch.setattr(fresh, "MANIFEST", SimpleNamespace(
        read_text=lambda **kwargs: json.dumps({"pairs": pairs})))
    calls = []

    def fake_run(manifest, output, problem, seed, regime, *, stop,
                 source_rule, response_stream):
        calls.append((output, problem, seed, regime, stop,
                      source_rule, response_stream))
        return {"completed": stop, "source_rule": source_rule,
                "response_stream": response_stream}

    monkeypatch.setattr(fresh, "run", fake_run)
    pilot = fresh.pilot()
    complete = fresh.complete()
    assert pilot["completed"] == 136
    assert calls[0][:4] == calls[1][:4]
    assert [row[4] for row in calls] == [136] + [257] * 12
    assert all(row[5:] == ("feasible", 20260928) for row in calls)
    assert complete["completed_physical_responses"] == 3084
