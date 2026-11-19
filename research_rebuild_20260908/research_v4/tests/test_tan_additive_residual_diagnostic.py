import numpy as np

from research_v4 import run_tan_additive_residual_diagnostic as diagnostic


def test_cv_prediction_exposes_only_training_designs_first_eight_responses(monkeypatch):
    designs = np.column_stack((np.arange(64), np.zeros((64, 4), dtype=int)))
    x = designs/63
    responses = np.zeros((64, 16, 3))
    responses[:, :8, :] = np.arange(64)[:, None, None]
    responses[:, 8:, :] = 999.
    fold = np.arange(64) % 4
    observed_slices = []
    saved = []

    monkeypatch.setattr(diagnostic, "PROBLEMS", ("RZDT1",))
    monkeypatch.setattr(diagnostic, "_panel_arrays",
                        lambda _: (designs, x, responses, fold))
    monkeypatch.setattr(diagnostic, "_write_new", lambda path, value: saved.append(value))

    def fake_fit(x_train, designs_train, observed, x_query):
        observed_slices.append((designs_train[:, 0].copy(), observed.copy()))
        return {kernel: {"converged": True, "fits": [{}, {}],
                         "mean": np.zeros((len(x_query), 2)).tolist(),
                         "latent_variance": np.ones((len(x_query), 2)).tolist(),
                         "noise_variance": np.ones((len(x_query), 2)).tolist()}
                for kernel in diagnostic.KERNELS}

    monkeypatch.setattr(diagnostic, "_fit_pair", fake_fit)
    diagnostic.predict_cv()
    assert len(observed_slices) == 4
    for ids, observed in observed_slices:
        assert observed.shape == (16, 8, 3)
        np.testing.assert_array_equal(observed[:, :, 0], np.broadcast_to(ids[:, None], (16, 8)))
        assert not np.any(observed == 999.)
    assert len(saved) == 1
    assert all(len(row["query_design_indices"]) == 48
               for row in saved[0]["problems"]["RZDT1"]["folds"])


def test_cv_scoring_counts_distinct_designs_before_repeated_fold_predictions():
    raw = np.zeros((64, 16, 3))
    folds = []
    for k in range(4):
        indices = np.flatnonzero(np.arange(64) % 4 != k)
        mean = np.zeros((48, 2))
        mean[indices == 0, 0] = 4.
        folds.append({"query_design_indices": indices.tolist(),
                      "models": {"isotropic": {
                          "converged": True, "mean": mean.tolist(),
                          "latent_variance": np.ones((48, 2)).tolist(),
                          "noise_variance": np.ones((48, 2)).tolist()}}})
    score = diagnostic._cv_scores(folds, raw, np.zeros((64, 2)), "isotropic")
    assert score["distinct_test_designs"] == 64
    assert score["design_fold_predictions"] == 192
    np.testing.assert_allclose(score["objectives"][0]["holdout_sample_mean_rmse"], .5)
    assert score["objectives"][0]["analytic_latent_mean_95_coverage"] == 63/64
    assert score["objectives"][1]["analytic_latent_mean_95_coverage"] == 1.


def test_cross_prediction_uses_opposite_state_designs_without_its_responses(monkeypatch):
    train_calls, saved = [], []
    monkeypatch.setattr(diagnostic, "PROBLEMS", ("RZDT1",))
    monkeypatch.setattr(diagnostic, "SEEDS", (13, 14))
    monkeypatch.setattr(diagnostic, "_write_new", lambda path, value: saved.append(value))

    def fake_prefix(problem, seed):
        train_calls.append(seed)
        designs = [(first,) + (0,)*4 for first in range(0 if seed == 13 else 16,
                                                       16 if seed == 13 else 32)]
        x = np.asarray(designs)/100
        return designs, x, np.full(16, 8), np.zeros((16, 2)), np.ones((16, 2))

    def fake_read(path):
        assert path.name == "initial_designs.json"
        seed = 13 if "_13" in str(path) else 14
        return {"designs": [[first, 0, 0, 0, 0]
                            for first in range(0 if seed == 13 else 16,
                                               16 if seed == 13 else 32)
                            for _ in range(8)]}

    monkeypatch.setattr(diagnostic, "_shared_prefix", fake_prefix)
    monkeypatch.setattr(diagnostic, "_read", fake_read)
    monkeypatch.setattr(diagnostic, "_fit_summary_pair",
                        lambda *args: {kernel: {"converged": True}
                                       for kernel in diagnostic.KERNELS})
    diagnostic.predict_cross()
    assert train_calls == [13, 14]
    assert len(saved) == 1
    assert all(len(row["query_designs"]) == 16
               for row in saved[0]["directed_comparisons"].values())
