"""The held-out response cannot enter either model's prequential fit."""

import numpy as np

from research_v4 import analyze_tan_stress_prequential as diagnostic
from research_v4.discrete import DiscreteDomain


def test_stress_prediction_uses_only_strict_response_prefix(monkeypatch):
    domain = DiscreteDomain(((0, 1),) * 5)
    a, b = (0,) * 5, (1,) + (0,) * 4
    rows = [(a, -.2, 0), (a, .3, 1), (b, -.4, 0), (b, .8, 1)]
    fitted = []

    class Binary:
        diagnostics = {"training_observations": 3}

        def predict(self, query):
            return {"probability": np.array([.2]),
                    "latent_mean": np.array([-1.]),
                    "latent_variance": np.array([.4])}

    class Continuous:
        def predict(self, query):
            return {"probability": np.array([.3]), "mean": np.array([-.1]),
                    "latent_variance": np.array([.01]),
                    "noise_variance": np.array([.0025])}

    def binary_fit(x, counts, events, *, residual, fixed_feature_amplitude):
        fitted.append(("binary", int(counts.sum()), int(events.sum())))
        assert fixed_feature_amplitude == 10. and residual is False
        return Binary()

    def continuous_fit(x, designs, g_values, *, residual, heteroscedastic):
        fitted.append(("continuous", list(g_values)))
        assert residual is False and heteroscedastic is False
        return Continuous()

    monkeypatch.setattr(diagnostic, "fit_risk", binary_fit)
    monkeypatch.setattr(diagnostic, "fit_constraint_risk", continuous_fit)
    first = diagnostic._predict(rows, 3, b, 10., domain)
    altered = rows[:3] + [(b, -99., 0)]
    second = diagnostic._predict(altered, 3, b, 10., domain)
    assert first == second
    assert fitted == [("binary", 3, 1), ("continuous", [-.2, .3, -.4])] * 2
