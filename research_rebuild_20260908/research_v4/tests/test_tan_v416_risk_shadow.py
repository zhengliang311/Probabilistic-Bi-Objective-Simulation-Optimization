"""The shadow arm must use only the saved pre-response prefix."""

import numpy as np
import pytest
from scipy.special import ndtr, ndtri

from research_v4.tan_stress_benchmarks import TanStressBenchmark
from research_v4 import tan_v416_risk_shadow as shadow


def _rows(count):
    return [{"call": i + 1, "design": [i % 3, 0, 0, 0, 0],
             "response": [0., 0., float(i) / 100.]}
            for i in range(count)]


def test_fixed_panel_preassigned_disjoint_and_reproducible():
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain
    initial = [(first, 0, 0, 0, 0) for first in range(4)]
    panel = shadow.make_fixed_panel(domain, initial, problem_code=5,
                                    geometry_seed=2026100415)
    assert panel == shadow.make_fixed_panel(domain, initial, problem_code=5,
                                            geometry_seed=2026100415)
    axis = tuple((first, 0, 0, 0, 0) for first in domain.levels[0])
    assert len(panel) == 256 == len(set(panel))
    assert not set(panel) & (set(initial) | set(axis))


def test_shadow_fit_uses_128_initial_raw_g_then_one_new_raw_g(monkeypatch):
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain
    fits = []

    class FakeRstar:
        def __init__(self, updates=()):
            self.updates = updates

        def update_with_raw_g(self, x, raw_g):
            return FakeRstar(self.updates + ((tuple(x[0]), raw_g),))

    def fit_rstar(x, raw_g, **kwargs):
        fits.append((len(x), raw_g.copy(), kwargs["initial_count"]))
        return FakeRstar()

    g0_counts = []

    def fit_g0(x, designs, raw_g, **kwargs):
        g0_counts.append(len(raw_g))
        return object()

    monkeypatch.setattr(shadow, "fit_shrunk_hetero_constraint", fit_rstar)
    monkeypatch.setattr(shadow, "fit_constraint_risk", fit_g0)
    initial = shadow.fit_shadow_state(_rows(128), domain, problem_code=5,
                                      geometry_seed=2026100415, arm_code=0)
    next_state = shadow.fit_shadow_state(_rows(129), domain, problem_code=5,
                                         geometry_seed=2026100415, arm_code=1,
                                         previous=initial)
    assert [row[0] for row in fits] == [128]
    assert fits[0][2] == 128
    np.testing.assert_allclose(fits[0][1], np.arange(128) / 100.)
    assert g0_counts == [128, 129]
    assert next_state.training_responses == 129
    assert next_state.rstar.updates == ((domain.normalize((2, 0, 0, 0, 0)), 1.28),)


def test_query_summary_records_physical_risk_and_prefix_visit_state():
    domain = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian").domain

    class FakeG0:
        diagnostics = {"converged": True}

        def predict(self, x):
            return {"mean": np.array([-.2]),
                    "latent_variance": np.array([.04]),
                    "noise_variance": np.array([.01]),
                    "probability": np.array([ndtr(-.2 / np.sqrt(.05))])}

    class FakeRstar:
        diagnostics = {"importance_ess": 70.}

        def summarize(self, x):
            return {"posterior_mean_event_probability": np.array([.08]),
                    "posterior_feasibility_probability": np.array([.62]),
                    "posterior_mean_quantile_95": np.array([-.03])}

    point = (2, 0, 0, 0, 0)
    prediction = shadow.predict_shadow(
        shadow.ShadowState(FakeG0(), FakeRstar(), 128), [point], domain,
        visited_designs=[(1, 0, 0, 0, 0)], phase="query", arm="sequential",
        selected_design=point)
    row = prediction["points"][0]
    assert prediction["training_responses"] == 128
    assert row["design"] == list(point) and row["visited"] is False
    assert row["G0"]["p_hat"] == pytest.approx(ndtr(-.2 / np.sqrt(.05)))
    assert row["G0"]["Q"] == pytest.approx(
        ndtr((ndtri(.05) * .1 + .2) / .2))
    assert row["G0"]["mean_q95"] == pytest.approx(-.2 + ndtri(.95) * .1)
    assert row["Rstar"] == {"p_hat": .08, "Q": .62, "mean_q95": -.03}
    assert "true_p" not in str(prediction)
