import numpy as np

from research_v4.conditional_knowledge_gradient import _draw_paths, conditional_path_kg
from research_v4.selection_path_extension import replay_extend_selection_paths


def _moments():
    means = np.array([[.2, .7], [.6, .2], [.4, .5]])
    covariance = np.array([[.1, .03, .02], [.03, .2, -.01], [.02, -.01, .1]])
    return means, np.stack((covariance, 2*covariance)), np.full(3, -2.), covariance


def test_extension_replays_entire_original_block_before_appending_paths():
    means, covariances, risk_mean, risk_covariance = _moments()
    stream = np.random.SeedSequence(927).spawn(3)[0]
    extended = replay_extend_selection_paths(means, covariances, risk_mean, risk_covariance, stream)
    rng = np.random.default_rng(stream)
    # Repeat the original algorithm's order explicitly, including every auxiliary.
    for start, count in ((0, 128), (128, 384)):
        expected = {
            "base_objectives": np.stack([
                _draw_paths(means[:, j], covariances[j], rng, count) for j in range(2)], axis=2),
            "base_risk": _draw_paths(risk_mean, risk_covariance, rng, count),
            "objective_auxiliary": rng.standard_normal((count, 2)),
            "risk_auxiliary": rng.standard_normal(count),
            "risk_truncation_uniforms": rng.random(count),
        }
        for key, values in expected.items():
            assert len(extended[key]) == 512
            np.testing.assert_array_equal(extended[key][start:start+count], values)


def test_injected_prefix_exactly_reproduces_old_selection_and_leaves_selection_rng_untouched():
    means, covariances, risk_mean, risk_covariance = _moments()
    streams = np.random.SeedSequence(928).spawn(3)
    extended = replay_extend_selection_paths(means, covariances, risk_mean, risk_covariance, streams[0])
    prefix = {key: values[:128] for key, values in extended.items()}
    settings = dict(
        objective_means=means, objective_covariances=covariances, noise_variances=np.full((3, 2), .1),
        risk_mean=risk_mean, risk_covariance=risk_covariance, action_indices=[0, 1],
        reference=[1., 1.], n_paths=128, max_selected=2)
    original = conditional_path_kg(**settings, rng=np.random.default_rng(streams[0]),
                                   fantasy_rng=np.random.default_rng(streams[1]), n_fantasies=4)
    injected_rng = np.random.default_rng(9999)
    before = injected_rng.bit_generator.state
    injected = conditional_path_kg(**settings, rng=injected_rng,
                                   fantasy_rng=np.random.default_rng(streams[1]), n_fantasies=4,
                                   selection_draws=prefix)
    assert injected_rng.bit_generator.state == before
    for key in ("baseline_indices", "baseline_utility", "validation_cutoff"):
        assert original[key] == injected[key]
    timing = {"seconds", "action_setup_seconds", "fantasy_seconds"}
    for old, new in zip(original["actions"], injected["actions"]):
        assert {key: value for key, value in old.items() if key not in timing} == {
            key: value for key, value in new.items() if key not in timing}
    # Independent fantasy length changes neither selection RNG nor shared sets/scores.
    shorter = conditional_path_kg(**settings, rng=injected_rng,
                                  fantasy_rng=np.random.default_rng(streams[1]), n_fantasies=2,
                                  selection_draws=prefix)
    assert injected_rng.bit_generator.state == before
    for old, new in zip(original["actions"], shorter["actions"]):
        for key in ("fantasy_objective_observations", "branch_selected_indices", "branch_utilities",
                    "incumbent_branch_utilities", "posterior_utilities"):
            assert old[key][:2] == new[key]
