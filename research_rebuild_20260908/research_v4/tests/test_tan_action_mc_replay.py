"""An old numerical replay cannot masquerade as the current fixed state."""

from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from uuid import uuid4

import pytest

from research_v4 import diagnose_tan_action_mc_replay as replay_module
from research_v4.diagnose_tan_action_mc_replay import _one_replay


@contextmanager
def _workspace_test_dir():
    root = Path(__file__).resolve().parents[2] / "outputs"
    path = root / f"_v410_mc_cache_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        target = path.resolve()
        if root.resolve() not in target.parents:
            raise ValueError("test directory is outside project outputs")
        shutil.rmtree(target)


@pytest.mark.parametrize("field,wrong", [
    ("mc_stream", 20261009),
    ("candidate_action_stream", 20261009),
    ("response_prefix_calls", 127),
    ("scored_actions", 15),
])
def test_cached_replay_rejects_changed_contract(field, wrong):
    with _workspace_test_dir() as output:
        cache = {"problem": "RZDT1", "geometry_seed": 2026100413,
                 "allocation": "A", "call": 129, "replicate": 1,
                 "new_physical_calls": 0, "candidate_action_stream": 20261005,
                 "mc_stream": 20261007, "response_prefix_calls": 128,
                 "scored_actions": 16,
                 "replay_decision_seconds_by_stage": {"fit": 1.0},
                 "replay_process_wall_seconds_total": 1.0}
        cache[field] = wrong
        (output / "RZDT1_2026100413_A_129_1.json").write_text(
            json.dumps(cache), encoding="utf-8")
        with pytest.raises(ValueError, match="existing replay differs"):
            _one_replay(output / "missing_source", output,
                        "RZDT1", 2026100413, "A", 129, 1)


def test_cached_replay_rejects_changed_model_diagnostics():
    with _workspace_test_dir() as test_dir:
        source = test_dir / "source"
        folder = source / "RZDT1_2026100413" / "A"
        folder.mkdir(parents=True)
        (folder / "decision_129.json").write_text(json.dumps({
            "model_diagnostics": {"objectives": [1, 2], "risk": 3},
            "model_refit_calls": {"objectives": 128, "risk_amplitude": None},
        }), encoding="utf-8")
        output = test_dir / "output"
        output.mkdir()
        cache = {"problem": "RZDT1", "geometry_seed": 2026100413,
                 "allocation": "A", "call": 129, "replicate": 1,
                 "new_physical_calls": 0, "candidate_action_stream": 20261005,
                 "mc_stream": 20261007, "response_prefix_calls": 128,
                 "scored_actions": 16,
                 "replay_decision_seconds_by_stage": {"fit": 1.0},
                 "replay_process_wall_seconds_total": 1.0,
                 "model_diagnostics": {"objectives": [1, 2], "risk": 4},
                 "model_refit_calls": {"objectives": 128, "risk_amplitude": None}}
        (output / "RZDT1_2026100413_A_129_1.json").write_text(
            json.dumps(cache), encoding="utf-8")
        with pytest.raises(ValueError, match="cached replay model differs"):
            _one_replay(source, output, "RZDT1", 2026100413, "A", 129, 1)


@pytest.mark.parametrize("field,wrong", [
    ("mc_stream", 20261007),
    ("selection_paths", 128),
    ("fantasies", 8),
    ("evaluation_paths", 2048),
    ("replay_action_scores", []),
    ("replay_acquisition", None),
])
def test_cached_high_precision_rejects_changed_numerical_contract(field, wrong):
    with _workspace_test_dir() as test_dir:
        source = test_dir / "source"
        folder = source / "RZDT2_2026100413" / "B"
        folder.mkdir(parents=True)
        original_settings = {"selection_paths": 128, "fantasies": 8,
                             "evaluation_paths": 2048}
        acquisition = {"fallback_triggered": False}
        diagnostics = {"objectives": [1, 2], "risk": 3}
        refit = {"objectives": 128, "risk_amplitude": None}
        (folder / "decision_160.json").write_text(json.dumps({
            "settings": original_settings, "acquisition": acquisition,
            "model_diagnostics": diagnostics, "model_refit_calls": refit,
        }), encoding="utf-8")
        output = test_dir / "output"
        output.mkdir()
        high_settings = {"selection_paths": 512, "fantasies": 16,
                         "evaluation_paths": 8192}
        cache = {"problem": "RZDT2", "geometry_seed": 2026100413,
                 "allocation": "B", "call": 160, "replicate": 1,
                 "new_physical_calls": 0, "candidate_action_stream": 20261005,
                 "mc_stream": 20261011, "response_prefix_calls": 159,
                 "scored_actions": 16,
                 "replay_decision_seconds_by_stage": {"fit": 1.0},
                 "replay_process_wall_seconds_total": 1.0,
                 "model_diagnostics": diagnostics, "model_refit_calls": refit,
                 "replay_settings": high_settings,
                 "original_acquisition": acquisition,
                 "replay_acquisition": {"fallback_triggered": True},
                 "original_action_scores": [0]*16,
                 "replay_action_scores": [0]*16}
        if field in high_settings:
            cache["replay_settings"][field] = wrong
        else:
            cache[field] = wrong
        (output / "RZDT2_2026100413_B_160_1.json").write_text(
            json.dumps(cache), encoding="utf-8")
        with pytest.raises(ValueError, match="existing replay differs"):
            _one_replay(source, output, "RZDT2", 2026100413, "B", 160, 1,
                        mc_streams=(20261011, 20261012), selection_paths=512,
                        fantasies=16, evaluation_paths=8192)


def test_high_precision_runs_only_three_frozen_states(monkeypatch):
    with _workspace_test_dir() as test_dir:
        source = test_dir / "source"
        source.mkdir()
        (source / "completion.json").write_text(
            json.dumps({"actual_physical_calls": 2112}), encoding="utf-8")
        calls = []

        def fake_replay(*args, **kwargs):
            calls.append((args[4], args[5], args[6], kwargs))
            return {"replay_acquisition": {"fallback_triggered": False}}

        monkeypatch.setattr(replay_module, "_one_replay", fake_replay)
        summary = replay_module.run_high_precision(source, test_dir / "output")
        assert [(arm, call, rep) for arm, call, rep, _ in calls] == [
            ("A", 160, 1), ("A", 160, 2),
            ("B", 160, 1), ("B", 160, 2),
            ("C", 129, 1), ("C", 129, 2)]
        assert all(kw == {"mc_streams": (20261011, 20261012),
                          "selection_paths": 512, "fantasies": 16,
                          "evaluation_paths": 8192} for _, _, _, kw in calls)
        assert summary["new_physical_calls"] == 0
