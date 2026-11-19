"""Meaningful checks for independent validation timing and physical accounting."""

import json
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import validate_tan_v421_comparison as subject


ITEM = {"problem": "RZDT1", "geometry_seed": 2026100421, "policy": "G0"}
DESIGN = (0, 0, 0, 0, 0)


@pytest.fixture
def job_dir():
    path = subject.ROOT / "outputs" / "test_fixtures" / f"v421_validation_{uuid4().hex}"
    path.mkdir(parents=True)
    return path


def test_incomplete_search_cannot_start_validation(job_dir, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("validation invoked before all searches finished")
    monkeypatch.setattr(subject, "_validate_design", forbidden)
    with pytest.raises((FileNotFoundError, ValueError)):
        subject.run(job_dir)


def test_cutoff_and_independent_policy_design_replication_rngs():
    assert subject.CUTOFF == 13
    first = subject.validation_rng("RZDT1", 2026100421, "G0", DESIGN, 1).normal(size=6)
    repeated = subject.validation_rng("RZDT1", 2026100421, "G0", DESIGN, 1).normal(size=6)
    np.testing.assert_array_equal(first, repeated)
    alternatives = [subject.validation_rng("RZDT1", 2026100421, policy, design, rep).normal(size=6)
                    for policy, design, rep in
                    (("G1", DESIGN, 1), ("G0", (1, 0, 0, 0, 0), 1), ("G0", DESIGN, 2))]
    assert all(not np.array_equal(first, alternative) for alternative in alternatives)


def test_complete_vectors_are_billed_once_and_successful_job_resumes(job_dir):
    calls = []
    def factory(_problem, _rng):
        def simulate(design):
            calls.append(design)
            return (len(calls), 2 * len(calls), (-1.) ** len(calls))
        return simulate
    result = subject._validate_design(job_dir, ITEM, 0, DESIGN,
                                      replications=4, cutoff=2, simulator_factory=factory)
    assert len(calls) == 4
    assert result["completed_physical_calls"] == result["attempted_physical_calls"] == 4
    assert result["violations"] == 2 and result["accepted"]
    np.testing.assert_array_equal(result["mean_response"], [2.5, 5., 0.])
    rows = subject._responses(job_dir / "responses_0.jsonl")
    assert len(rows) == 4 and all(len(row["response"]) == 3 for row in rows)
    assert subject._validate_design(job_dir, ITEM, 0, DESIGN,
                                    replications=4, cutoff=2, simulator_factory=factory) == result
    assert len(calls) == 4


def test_failed_physical_attempt_is_preserved_and_not_repeated(job_dir):
    calls = []
    def factory(_problem, _rng):
        def simulate(design):
            calls.append(design)
            if len(calls) == 2:
                raise RuntimeError("simulation interrupted")
            return (1., 2., -1.)
        return simulate
    with pytest.raises(RuntimeError, match="simulation interrupted"):
        subject._validate_design(job_dir, ITEM, 0, DESIGN,
                                 replications=4, cutoff=2, simulator_factory=factory)
    assert len(calls) == 2
    assert len(subject._responses(job_dir / "responses_0.jsonl")) == 1
    assert json.loads((job_dir / "pending_0.json").read_text())["replication"] == 2
    with pytest.raises(RuntimeError, match="will not be repeated"):
        subject._validate_design(job_dir, ITEM, 0, DESIGN,
                                 replications=4, cutoff=2, simulator_factory=factory)
    assert len(calls) == 2
