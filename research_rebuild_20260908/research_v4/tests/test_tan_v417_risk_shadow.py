"""G1 shadow predictions use only the available raw-G response prefix."""

import numpy as np
import pytest
from scipy.special import ndtr, ndtri

from research_v4.tan_stress_benchmarks import TanStressBenchmark
from research_v4 import tan_v417_risk_shadow as shadow


def _rows(count):
    return [{"call": i + 1, "design": [i % 3, 0, 0, 0, 0],
             "response": [float(i + 100), float(i + 200), float(i) / 100.]}
            for i in range(count)]


def test_panel_is_preassigned_and_disjoint():
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain
    initial = [(first, 0, 0, 0, 0) for first in range(4)]
    panel = shadow.make_fixed_panel(domain, initial, problem_code=5,
                                    geometry_seed=2026100417)
    axis = {(first, 0, 0, 0, 0) for first in domain.levels[0]}
    assert panel == shadow.make_fixed_panel(domain, initial, problem_code=5,
                                            geometry_seed=2026100417)
    assert len(panel) == 256 == len(set(panel))
    assert not set(panel) & (set(initial) | axis)


def test_both_fits_use_same_raw_g_prefix_and_g1_is_heteroscedastic(monkeypatch):
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain
    fits = []

    def fake_fit(x, designs, raw_g, **kwargs):
        fits.append((len(x), tuple(raw_g), tuple(map(tuple, designs)), kwargs))
        return object()

    monkeypatch.setattr(shadow, "fit_constraint_risk", fake_fit)
    initial = shadow.fit_shadow_state(_rows(128), domain, problem_code=5,
                                      geometry_seed=2026100417, arm_code=0)
    same = shadow.fit_shadow_state(_rows(128), domain, problem_code=5,
                                   geometry_seed=2026100417, arm_code=1,
                                   previous=initial)
    next_state = shadow.fit_shadow_state(_rows(129), domain, problem_code=5,
                                         geometry_seed=2026100417, arm_code=1,
                                         previous=initial)
    assert same is initial
    assert [f[0] for f in fits] == [128, 128, 129, 129]
    assert fits[0][1] == fits[1][1] == tuple(np.arange(128) / 100.)
    assert fits[2][1][-1] == fits[3][1][-1] == pytest.approx(1.28)
    assert all(f[3]["residual"] is False for f in fits)
    assert [f[3]["heteroscedastic"] for f in fits] == [False, True, False, True]
    assert next_state.training_responses == 129


def test_query_summary_uses_each_fitted_noise_field_without_truth():
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain

    class FakeRisk:
        diagnostics = {"converged": True}

        def __init__(self, noise):
            self.noise = noise

        def predict(self, x):
            mean, latent = -.2, .04
            return {"mean": np.array([mean]),
                    "latent_variance": np.array([latent]),
                    "noise_variance": np.array([self.noise]),
                    "probability": np.array([ndtr(mean / np.sqrt(latent + self.noise))])}

    point = (2, 0, 0, 0, 0)
    prediction = shadow.predict_shadow(
        shadow.ShadowState(FakeRisk(.01), FakeRisk(.09), 128), [point], domain,
        visited_designs=[(1, 0, 0, 0, 0)], phase="query", arm="sequential",
        selected_design=point)
    assert prediction["training_responses"] == 128
    row = prediction["points"][0]
    assert row["design"] == list(point) and row["visited"] is False
    for label, noise in (("G0", .01), ("G1", .09)):
        sd = np.sqrt(noise)
        assert row[label]["p_hat"] == pytest.approx(ndtr(-.2 / np.sqrt(.04 + noise)))
        assert row[label]["Q"] == pytest.approx(ndtr((ndtri(.05) * sd + .2) / .2))
        assert row[label]["mean_q95"] == pytest.approx(-.2 + ndtri(.95) * sd)
    assert "true_p" not in str(prediction)
    assert prediction["g1_diagnostics"]["converged"] is True
