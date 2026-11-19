import numpy as np

from research_v4.tan_model_diagnostic import objective_scores, risk_scores, summarize


def test_training_summary_does_not_read_unrevealed_replicates():
    designs = np.array([[1, 0], [2, 0]])
    raw = np.array([[[1, 2, -1], [3, 4, 1], [999, 999, 1]],
                    [[5, 8, 0], [7, 10, -1], [999, 999, 1]]], dtype=float)
    n, mean, sse, violations = summarize(designs, raw, np.array([2, 2]))
    np.testing.assert_array_equal(n, [2, 2])
    np.testing.assert_allclose(mean, [[2, 3], [6, 9]])
    np.testing.assert_allclose(sse, [[2, 2], [2, 2]])
    np.testing.assert_array_equal(violations, [1, 0])


def test_scores_distinguish_noisy_events_and_latent_risk_error():
    pred = {"risk_feature_probability": np.array([.5, .5]),
            "risk_feature_latent_mean": np.zeros(2),
            "risk_feature_latent_variance": np.ones(2)}
    raw = np.zeros((2, 2, 3))
    raw[:, :, 2] = [[-1, 1], [1, -1]]
    scores = risk_scores(pred, "feature", raw, np.array([.5, .5]))
    assert scores["probability_rmse"] == 0
    assert scores["brier"] == .25
    assert scores["true_unsafe_designs"] == 2
    assert scores["unsafe_predicted_feasible"] == 0


def test_response_interval_includes_latent_and_physical_variance():
    pred = {"m_mean": np.zeros((2, 2)), "m_latent_variance": np.ones((2, 2)),
            "m_noise_variance": np.ones((2, 2))}
    raw = np.full((2, 2, 3), 2.5)
    scores = objective_scores(pred, "m", raw, np.zeros((2, 2)), 1.)
    assert all(s["response_95_coverage"] == 1 for s in scores)
    assert all(s["latent_95_coverage"] == 1 for s in scores)
