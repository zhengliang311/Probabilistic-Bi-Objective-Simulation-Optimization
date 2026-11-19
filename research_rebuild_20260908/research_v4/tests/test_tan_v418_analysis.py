"""v4.18 scoring checks the primary validation expectation independently."""

from itertools import product
from pathlib import Path
from uuid import uuid4

import pytest

from research_v4 import analyze_tan_v418_prospective as analysis
from research_v4.terminal import hypervolume_2d


def test_rectangle_expectation_matches_independent_subset_enumeration():
    items = [(0.2, 0.8, .7), (0.5, 0.3, .4), (0.4, 0.6, .9)]
    reference = (1., 1.)
    brute = 0.
    for mask in product((False, True), repeat=len(items)):
        mass = 1.
        chosen = []
        for keep, (x, y, retain) in zip(mask, items):
            mass *= retain if keep else 1.-retain
            if keep:
                chosen.append((x, y))
        brute += mass*hypervolume_2d(chosen, reference)
    assert analysis._expected_hv(items, reference) == pytest.approx(brute)
    assert analysis.CUTOFF == 13


def test_incomplete_ledger_fails_before_analytic_truth(monkeypatch):
    def forbidden(*args):
        raise AssertionError("analytic truth queried before complete records")

    monkeypatch.setattr(analysis, "TanStressBenchmark", forbidden)
    missing = Path(__file__).resolve().parents[2] / "outputs" / uuid4().hex
    with pytest.raises(FileNotFoundError):
        analysis.analyze(missing)


def test_recommendation_must_match_exact_response_prefix():
    rows = [{"call": 1, "design": [0], "response": [1., 2., -1.]}]
    record = {"checkpoint": 1, "training_responses": 1,
              "problem_code": 1, "geometry_seed": 2026100419,
              "reference": [1., 1.], "terminal_stream": analysis.TERMINAL_STREAM,
              "selection_paths": 2048, "max_selected": analysis.K,
              "nominal_validation_replications": analysis.N_VALIDATION,
              "validation_cutoff_used_in_working_rule": analysis.CUTOFF,
              "new_physical_calls": 0,
              "response_prefix": rows,
              "visited_designs": [[0]], "recommended_indices": [0],
              "recommended_designs": [[0]]}
    analysis._recommendation(record, rows=rows, problem="RZDT1",
                             seed=2026100419, checkpoint=1, reference=[1., 1.])
    record["response_prefix"] = [{**rows[0], "response": [1., 2., 1.]}]
    with pytest.raises(ValueError, match="recommendation differs"):
        analysis._recommendation(record, rows=rows, problem="RZDT1",
                                 seed=2026100419, checkpoint=1,
                                 reference=[1., 1.])
