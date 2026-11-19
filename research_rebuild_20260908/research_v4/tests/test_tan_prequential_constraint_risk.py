"""The scored response and every future response are excluded from both fits."""

import json
from io import StringIO
from pathlib import Path

import numpy as np
import pytest

from research_v4 import analyze_tan_prequential_constraint_risk as diagnostic
from research_v4.discrete import DiscreteDomain


def test_both_risk_fits_receive_only_the_strict_response_prefix(monkeypatch):
    domain = DiscreteDomain(((0, 1), (0, 1)))
    rows = [((0, 0), -.2, 0), ((0, 0), .3, 1), ((1, 0), -.4, 0),
            ((1, 1), .8, 1), ((0, 1), 2., 1)]
    seen = []

    class Binary:
        diagnostics = {"training_observations": 3, "selected_feature_amplitude": 10.}

        def predict(self, query):
            return {"probability": np.array([.2]),
                    "latent_mean": np.array([-.8]),
                    "latent_variance": np.array([.4])}

    class Continuous:
        def predict(self, query):
            return {"probability": np.array([.3])}

    def fake_binary(x, counts, events, *, residual, fixed_feature_amplitude):
        seen.append(("binary", list(counts), list(events)))
        assert not residual and fixed_feature_amplitude == 10.
        assert counts.sum() == 3 and events.sum() == 1
        return Binary()

    def fake_continuous(x, designs, g, *, residual, heteroscedastic):
        seen.append(("continuous", list(designs), list(g)))
        assert not residual and not heteroscedastic
        assert list(g) == [-.2, .3, -.4]
        return Continuous()

    monkeypatch.setattr(diagnostic, "fit_risk", fake_binary)
    monkeypatch.setattr(diagnostic, "fit_constraint_risk", fake_continuous)
    first = diagnostic._predict_prefix(rows, 3, (1, 1), 10., domain)
    changed = rows[:3] + [((1, 1), -99., 0), ((0, 1), -88., 0)]
    second = diagnostic._predict_prefix(changed, 3, (1, 1), 10., domain)
    assert first == second
    assert len(seen) == 4
    assert 0 <= first["event_probit_posterior_feasibility"] <= 1


def test_saved_model_cannot_claim_future_response(monkeypatch):
    event = json.dumps({
        "event": "model", "calls": 1,
        "risk": {"training_observations": 1, "training_violations": 0}}) + "\n"
    monkeypatch.setattr(Path, "open", lambda self, **kwargs: StringIO(event))
    domain = DiscreteDomain(((0, 1), (0, 1)))
    with pytest.raises(ValueError, match="outside its recorded prefix"):
        diagnostic._read_events(Path("arm"), domain)
