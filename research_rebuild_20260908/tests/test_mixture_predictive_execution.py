from fractions import Fraction as F
import json
from pathlib import Path
import uuid

import pytest

from research_v3 import replay_mixture_predictive_reference as replay_module
from research_v3 import run_location_scale_reference as original_runner


def _directory():
    base = Path(__file__).resolve().parents[1] / "audit" / "mixture_execution_tests"
    base.mkdir(parents=True, exist_ok=True)
    return base / uuid.uuid4().hex


def _source_fixture():
    original = Path(__file__).resolve().parents[1] / "outputs" / "location_scale_smoke"
    source = _directory()
    source.mkdir()
    (source / "protocol.json").write_bytes((original / "protocol.json").read_bytes())
    selected = {"world0_uniform_without_replacement_seed0", "world0_known_precision_order_seed0"}
    events = [json.loads(line) for line in (original / "execution_events.jsonl").read_text(encoding="utf-8").splitlines()]
    events = [event for event in events if event.get("run_id") in selected]
    (source / "execution_events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    for event in events:
        if event["state"] == "recommendation_frozen":
            target = source / event["relative_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((original / event["relative_path"]).read_bytes())
    rows = [row for row in json.loads((original / "run_results.json").read_text(encoding="utf-8")) if row["run_id"] in selected]
    (source / "run_results.json").write_text(json.dumps(rows), encoding="utf-8")
    return source


def test_replay_freezes_every_recommendation_before_truth_and_never_samples(monkeypatch):
    source, output = _source_fixture(), _directory()
    old_hash = replay_module._sha256(source / "run_results.json")
    actual_read = Path.read_text
    observed_truth_reads = []

    def checked_read(path, *args, **kwargs):
        if path.resolve() == (source / "run_results.json").resolve():
            events = [json.loads(line) for line in actual_read(output / "execution_events.jsonl", encoding="utf-8").splitlines()]
            assert events[-1]["state"] == "all_replay_recommendations_frozen"
            frozen = [event for event in events if event["state"] == "recommendation_frozen"]
            assert len(frozen) == 4
            for event in frozen:
                assert replay_module._sha256(output / event["relative_path"]) == event["sha256"]
            observed_truth_reads.append(path)
        return actual_read(path, *args, **kwargs)

    def forbidden_sampler(*args, **kwargs):
        raise AssertionError("Replaying saved responses must not instantiate a sampler")

    monkeypatch.setattr(Path, "read_text", checked_read)
    monkeypatch.setattr(original_runner, "RawLocationScaleSampler", forbidden_sampler)
    summary = replay_module.replay([source], output)
    assert len(observed_truth_reads) == 1
    assert summary["runs"] == 2 and summary["nested_terminal_rows"] == 4
    assert summary["replayed_existing_responses"] == 48
    assert summary["new_online_trajectory_calls"] == summary["new_independent_evaluation_calls"] == 0
    assert replay_module._sha256(source / "run_results.json") == old_hash
    with pytest.raises(FileExistsError):
        replay_module.replay([source], output)


@pytest.mark.parametrize("corruption", ["order", "interval", "original_hash", "work_budget", "overlap"])
def test_invalid_source_cannot_start_inference(corruption):
    source, output = _source_fixture(), _directory()
    sources = [source]
    if corruption == "work_budget":
        path = source / "protocol.json"
        protocol = json.loads(path.read_text(encoding="utf-8"))
        protocol["learner_parameters"]["max_boxes"] = 512
        path.write_text(json.dumps(protocol), encoding="utf-8")
    elif corruption == "overlap":
        sources.append(source)
    else:
        path = source / "execution_events.jsonl"
        events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if corruption == "original_hash":
            next(event for event in events if event["state"] == "recommendation_frozen")["sha256"] = "0" * 64
        else:
            event = next(event for event in events if event["state"] == "inference_updated")
            if corruption == "order":
                event["key"] = 31
            else:
                event["response"]["midpoint"] = str(F(event["response"]["midpoint"]) + 10)
        path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    with pytest.raises(ValueError):
        replay_module.replay(sources, output)
    assert not output.exists()
