"""The heteroscedastic fit cannot read the response it predicts."""

import numpy as np

from research_v4 import analyze_tan_stress_variance_fresh as diagnostic
from research_v4.discrete import DiscreteDomain


def test_heteroscedastic_prediction_uses_strict_prefix(monkeypatch):
    domain = DiscreteDomain(((0, 1),) * 5)
    a, b = (0,) * 5, (1,) + (0,) * 4
    rows = [(a, -.2, 0), (a, .3, 1), (b, -.4, 0), (b, .8, 1)]
    seen = []

    class Fit:
        diagnostics = {"training_replicates": 3}

        def predict(self, query):
            return {"mean": np.array([-.1]), "noise_variance": np.array([.0025]),
                    "latent_variance": np.array([.01]),
                    "probability": np.array([.3])}

    def fake_fit(x, designs, g, *, residual, heteroscedastic):
        seen.append((list(designs), list(g)))
        assert residual is False and heteroscedastic is True
        return Fit()

    monkeypatch.setattr(diagnostic, "fit_constraint_risk", fake_fit)
    first = diagnostic._predict_heteroscedastic(rows, 3, b, domain)
    second = diagnostic._predict_heteroscedastic(rows[:3] + [(b, -99., 0)],
                                                  3, b, domain)
    assert first == second
    assert seen == [([a, a, b], [-.2, .3, -.4])] * 2
