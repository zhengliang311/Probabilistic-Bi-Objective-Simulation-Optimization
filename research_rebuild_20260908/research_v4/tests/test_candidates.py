import numpy as np
import pytest
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import binom, norm

from research_v4.candidates import draw_joint, propose_candidates
from research_v4 import candidates
from research_v4.discrete import DiscreteDomain
from research_v4.terminal import _marginal_gains, expected_hypervolume_2d


class FixedModel:
    def __init__(self, *, risk=False, noise=0., covariance=None):
        self.risk = risk
        self.noise = noise
        self.covariance = covariance
        self.calls = []

    def predict(self, x, *, covariance=False):
        self.calls.append(np.array(x, copy=True))
        mean = np.full(len(x), -4.) if self.risk else np.sum(x, axis=1)
        cov = np.zeros((len(x), len(x))) if self.covariance is None else self.covariance(x)
        return {"mean": mean, "latent_mean": mean, "covariance": cov,
                "noise_variance": np.full(len(x), self.noise)}


def test_joint_draw_retains_cross_design_covariance_and_ignores_response_noise():
    x = np.array([[0.], [1.], [0.]])
    covariance = lambda inputs: np.array([[1., .8], [.8, 2.]])
    model = FixedModel(noise=1e8, covariance=covariance)
    draws = draw_joint(model, x, np.random.default_rng(81), 30000)
    np.testing.assert_allclose(np.cov(draws[:, :2].T), [[1., .8], [.8, 2.]], atol=.045)
    np.testing.assert_array_equal(draws[:, 0], draws[:, 2])
    other = draw_joint(FixedModel(noise=0., covariance=covariance), x,
                       np.random.default_rng(81), 30000)
    np.testing.assert_array_equal(draws, other)
    assert len(model.calls) == 1
    assert len(model.calls[0]) == 2


def test_risk_draw_is_latent_h_without_bernoulli_noise():
    draws = draw_joint(FixedModel(risk=True, noise=100.), [[0.], [1.]],
                       np.random.default_rng(3), 10, risk=True)
    np.testing.assert_array_equal(draws, np.full((10, 2), -4.))


def test_joint_draw_rejects_materially_indefinite_covariance():
    model = FixedModel(covariance=lambda x: np.array([[1., 2.], [2., 1.]]))
    with pytest.raises(FloatingPointError, match="indefinite"):
        draw_joint(model, [[0.], [1.]], np.random.default_rng(1))


def test_bounded_proposals_are_legal_distinct_fresh_and_one_joint_draw_per_output():
    domain = DiscreteDomain((range(101),)*5)
    archive = [(50,)*5, (70,)*5, (20,)*5]
    objectives, risk = [FixedModel(), FixedModel()], FixedModel(risk=True)
    proposal = propose_candidates(domain, archive, [[.5, .5], [.7, .7], [.2, .2]],
                                  [0., .125, 0.], objectives, risk,
                                  np.random.default_rng(20))
    assert len(proposal.pool_designs) == len(set(proposal.pool_designs)) <= 512
    assert proposal.selected_design not in archive
    assert proposal.selected_design in proposal.pool_designs
    assert all(domain.validate_design(point) == point for point in proposal.pool_designs)
    assert all(proposal.pool_designs[i] not in archive for i in proposal.new_indices)
    np.testing.assert_allclose(proposal.normalized,
                               [domain.normalize(point) for point in proposal.pool_designs])
    assert proposal.diagnostics["global_attempts"] == 64
    assert proposal.diagnostics["guided_attempts"] == 192
    assert proposal.diagnostics["global_new"] <= 64
    assert proposal.diagnostics["guided_new"] <= 192
    for model in [*objectives, risk]:
        assert len(model.calls) == 1
        assert len(model.calls[0]) == len(proposal.pool_designs)


def test_local_moves_can_improve_an_observed_multistart():
    domain = DiscreteDomain((range(11),)*2)
    proposal = propose_candidates(domain, [(10, 10)], [[2., 2.]], [0.],
                                  [FixedModel(), FixedModel()], FixedModel(risk=True),
                                  np.random.default_rng(90), n_global=0, n_guided=24)
    assert sum(proposal.selected_design) < 20
    assert proposal.diagnostics["global_new"] == 0


def test_global_candidates_survive_predicted_infeasibility():
    class UnsafeModel(FixedModel):
        def predict(self, x, **kwargs):
            prediction = super().predict(x, **kwargs)
            prediction["latent_mean"] = np.full(len(x), 4.)
            return prediction

    proposal = propose_candidates(DiscreteDomain((range(1000),)), [(0,)], [[0., 0.]], [.5],
                                  [FixedModel(), FixedModel()], UnsafeModel(risk=True),
                                  np.random.default_rng(1), n_global=12, n_guided=0)
    assert proposal.diagnostics["global_new"] > 0
    assert len(proposal.new_indices) == proposal.diagnostics["global_new"]
    assert proposal.diagnostics["selected_sample_risk"] > .05


def test_saturated_domain_exits_without_repeated_sampling_or_model_calls():
    models, risk = [FixedModel(), FixedModel()], FixedModel(risk=True)
    proposal = propose_candidates(DiscreteDomain(((0, 1),)), [(0,), (1,)], [[0., 1.], [1., 0.]],
                                  [0., 0.], models, risk, np.random.default_rng(5))
    assert proposal.selected_design is None
    assert not len(proposal.new_indices)
    assert proposal.diagnostics["global_attempts"] == 64
    assert proposal.diagnostics["guided_attempts"] == 192
    assert all(not model.calls for model in [*models, risk])


def test_archive_cap_and_large_implicit_domain_do_not_enumerate_designs():
    domain = DiscreteDomain((range(10**9),)*5)
    archive = [(i,)*5 for i in range(300)]
    means = np.column_stack((np.arange(300), -np.arange(300)))
    proposal = propose_candidates(domain, archive, means, np.zeros(300),
                                  [FixedModel(), FixedModel()], FixedModel(risk=True),
                                  np.random.default_rng(4), n_global=2, n_guided=2)
    assert domain.cardinality == 10**45
    assert proposal.diagnostics["archive_retained"] == 256
    assert len(proposal.pool_designs) <= 260
    assert proposal.selected_design not in archive


def test_path_minimum_recovers_both_extremes_with_the_same_nine_weights():
    values = np.array([[0., 1.], [1., 0.]])
    first_weights = np.linspace(.05, .95, 9)
    weights = np.column_stack((first_weights, 1.-first_weights))
    risks, scale = np.zeros(2), np.array([1., 6.])
    observed_winners = [candidates._best_index(values, risks, w, [.01, .96], scale, .05)
                        for w in weights]
    sample_winners = [candidates._best_index(values, risks, w, values.min(axis=0), scale, .05)
                      for w in weights]
    assert set(observed_winners) == {0}
    assert set(sample_winners) == {0, 1}
    assert sample_winners[0] == 1
    assert sample_winners[-1] == 0


def test_sample_origin_uses_the_entire_pool_including_retained_archive():
    values = np.array([[-.4, 2.], [0., 1.], [1., 0.], [2., 2.]])

    class CoordinateModel(FixedModel):
        def __init__(self, output):
            super().__init__()
            self.output = output

        def predict(self, x, **kwargs):
            prediction = super().predict(x, **kwargs)
            prediction["mean"] = values[np.rint(x[:, 0]*3).astype(int), self.output]
            return prediction

    proposals = []
    for rule in ("observed", "sample_min"):
        proposals.append(propose_candidates(
            DiscreteDomain((range(4),)), [(0,), (3,)], [[.01, .96], [1.01, 6.96]], [0., 0.],
            [CoordinateModel(0), CoordinateModel(1)], FixedModel(risk=True),
            np.random.default_rng(22), n_paths=2, n_starts=1, n_guided=0, origin_rule=rule))
    observed, sample = proposals
    assert set(sample.pool_designs[i] for i in sample.new_indices) == {(1,), (2,)}
    assert observed.diagnostics["distinct_path_weight_winners"] == 1
    assert sample.diagnostics["distinct_path_weight_winners"] == 2
    # The first component minimum comes from retained design (0,), not a new action.
    np.testing.assert_array_equal(sample.diagnostics["posterior_path_origins"], [[-.4, 0.]]*2)
    assert sample.diagnostics["selected_origin"] == [-.4, 0.]
    assert sample.diagnostics["objective_origin"] == [.01, .96]
    assert sample.diagnostics["candidates_below_observed_origin"] == [2, 2]


def test_origin_ablation_preserves_pool_posterior_draws_and_random_stream(monkeypatch):
    recorded_draws = []
    real_draw = candidates.draw_joint

    def record_draw(*args, **kwargs):
        draws = real_draw(*args, **kwargs)
        recorded_draws.append(draws.copy())
        return draws

    monkeypatch.setattr(candidates, "draw_joint", record_draw)
    covariance = lambda x: .2*np.exp(-np.sum((x[:, None]-x[None, :])**2, axis=-1))
    proposals, states = [], []
    for rule in (None, "observed", "sample_min"):
        rng = np.random.default_rng(43)
        proposals.append(propose_candidates(
            DiscreteDomain((range(11),)*2), [(1, 1), (8, 9), (5, 2)],
            [[.01, .96], [1.01, 6.96], [.5, 3.]], [.0, .125, .0],
            [FixedModel(covariance=covariance), FixedModel(covariance=covariance)],
            FixedModel(risk=True, covariance=covariance), rng,
            n_global=12, n_guided=24, n_paths=3,
            **({} if rule is None else {"origin_rule": rule})))
        states.append(rng.bit_generator.state)
    default, observed, sample = proposals
    assert default.selected_design == observed.selected_design
    assert default.diagnostics == observed.diagnostics
    for proposal in (observed, sample):
        assert default.pool_designs == proposal.pool_designs
        np.testing.assert_array_equal(default.normalized, proposal.normalized)
        np.testing.assert_array_equal(default.new_indices, proposal.new_indices)
        assert default.diagnostics["objective_scale"] == proposal.diagnostics["objective_scale"]
        assert default.diagnostics["selected_path"] == proposal.diagnostics["selected_path"]
        assert default.diagnostics["selected_weight_index"] == proposal.diagnostics["selected_weight_index"]
    assert states[0] == states[1] == states[2]
    for output in range(3):
        np.testing.assert_array_equal(recorded_draws[output], recorded_draws[3+output])
        np.testing.assert_array_equal(recorded_draws[output], recorded_draws[6+output])
    objective_paths = np.stack(recorded_draws[6:8], axis=-1)
    np.testing.assert_array_equal(sample.diagnostics["posterior_path_origins"],
                                  objective_paths.min(axis=1))


def test_extreme_weights_recover_endpoint_in_a_narrow_scaled_direction():
    values = np.array([[2., 2.], [0., 1.], [1., 0.], [3., 3.]])

    class CoordinateModel(FixedModel):
        def __init__(self, output):
            super().__init__()
            self.output = output

        def predict(self, x, **kwargs):
            prediction = super().predict(x, **kwargs)
            prediction["mean"] = values[np.rint(x[:, 0]*3).astype(int), self.output]
            return prediction

    proposals = []
    for rule in ("standard", "extreme"):
        proposals.append(propose_candidates(
            DiscreteDomain((range(4),)), [(0,), (3,)], [[0., 0.], [1., 100.]], [0., 0.],
            [CoordinateModel(0), CoordinateModel(1)], FixedModel(risk=True),
            np.random.default_rng(22), n_paths=2, n_starts=1, n_guided=0,
            origin_rule="sample_min", weight_rule=rule))
    standard, extreme = proposals
    assert standard.pool_designs == extreme.pool_designs
    assert set(extreme.pool_designs[i] for i in extreme.new_indices) == {(1,), (2,)}
    assert standard.diagnostics["distinct_path_weight_winners"] == 1
    assert extreme.diagnostics["distinct_path_weight_winners"] == 2
    new_values = values[[point[0] for point in extreme.pool_designs]][extreme.new_indices]
    winners = []
    for proposal in proposals:
        winners.append([candidates._best_index(
            new_values, np.zeros(2), weight, proposal.diagnostics["selected_origin"],
            proposal.diagnostics["objective_scale"], .05)
            for weight in proposal.diagnostics["weights"]])
    assert [extreme.pool_designs[extreme.new_indices[i]] for i in winners[0]] == [(1,)]*9
    assert extreme.pool_designs[extreme.new_indices[winners[1][0]]] == (2,)


@pytest.mark.parametrize("origin_rule", ["observed", "sample_min"])
def test_weight_ablation_preserves_geometry_draws_and_random_stream(monkeypatch, origin_rule):
    recorded_draws = []
    real_draw = candidates.draw_joint

    def record_draw(*args, **kwargs):
        draws = real_draw(*args, **kwargs)
        recorded_draws.append(draws.copy())
        return draws

    monkeypatch.setattr(candidates, "draw_joint", record_draw)
    covariance = lambda x: .2*np.exp(-np.sum((x[:, None]-x[None, :])**2, axis=-1))
    # If extreme weights leaked into retention, design (9, 9) would displace
    # the chronological retained design (5, 5), changing the finite pool.
    archive = [(1, 1), (5, 5), (9, 9)]
    means = [[0., 1.], [1., 100.], [1., 0.]]
    proposals, states = [], []
    for rule in (None, "standard", "extreme"):
        rng = np.random.default_rng(43)
        proposals.append(propose_candidates(
            DiscreteDomain((range(11),)*2), archive, means, np.zeros(3),
            [FixedModel(covariance=covariance), FixedModel(covariance=covariance)],
            FixedModel(risk=True, covariance=covariance), rng,
            n_global=12, n_guided=24, n_paths=3, archive_cap=2, n_starts=2,
            origin_rule=origin_rule, **({} if rule is None else {"weight_rule": rule})))
        states.append(rng.bit_generator.state)
    default, standard, extreme = proposals
    assert default.selected_design == standard.selected_design
    assert default.diagnostics == standard.diagnostics
    assert default.pool_designs[:2] == ((1, 1), (5, 5))
    for proposal in (standard, extreme):
        assert default.pool_designs == proposal.pool_designs
        np.testing.assert_array_equal(default.normalized, proposal.normalized)
        np.testing.assert_array_equal(default.new_indices, proposal.new_indices)
        for field in ("archive_weights", "objective_scale", "posterior_path_origins",
                      "selected_origin", "selected_path", "selected_weight_index"):
            assert default.diagnostics[field] == proposal.diagnostics[field]
    assert states[0] == states[1] == states[2]
    for output in range(3):
        np.testing.assert_array_equal(recorded_draws[output], recorded_draws[3+output])
        np.testing.assert_array_equal(recorded_draws[output], recorded_draws[6+output])
    original_weights = np.asarray(standard.diagnostics["weights"])
    extreme_weights = np.asarray(extreme.diagnostics["weights"])
    np.testing.assert_array_equal(standard.diagnostics["archive_weights"], original_weights)
    np.testing.assert_array_equal(extreme_weights[1:-1], original_weights[1:-1])
    np.testing.assert_array_equal(extreme_weights[[0, -1]], [[.001, .999], [.999, .001]])


def test_coordinate_rule_preserves_original_pool_fallback_and_rng():
    class Landscape:
        def __init__(self, risk=False):
            self.risk = risk

        def predict(self, x, *, covariance=False):
            x = np.asarray(x)
            if self.risk:
                h = np.full(len(x), -4.)
                return {"latent_mean": h, "latent_variance": np.zeros(len(x)),
                        "probability": ndtr(h), "covariance": np.zeros((len(x), len(x)))}
            value = np.sum(x, axis=1)
            return {"mean": value, "covariance": np.zeros((len(x), len(x)))}

    inputs = (DiscreteDomain((range(5),)*2), [(4, 4)], [[2., 2.]], [0.],
              [Landscape(), Landscape()], Landscape(risk=True))
    results, states = [], []
    for rule in (None, "baseline", "coordinate"):
        rng = np.random.default_rng(801)
        results.append(propose_candidates(
            *inputs, rng, n_global=0, n_guided=16, n_paths=2,
            reference=[2., 2.], **({} if rule is None else {"candidate_rule": rule})))
        states.append(rng.bit_generator.state)
    default, old, augmented = results
    assert default.pool_designs == old.pool_designs
    assert default.selected_design == old.selected_design
    assert default.diagnostics == old.diagnostics
    assert augmented.pool_designs[:len(old.pool_designs)] == old.pool_designs
    assert old.selected_design == augmented.selected_design
    assert states[0] == states[1] == states[2]
    assert (0, 0) in augmented.pool_designs[len(old.pool_designs):]
    assert len(augmented.pool_designs) == len(set(augmented.pool_designs))
    assert len(augmented.pool_designs) - len(old.pool_designs) <= 64
    assert augmented.diagnostics["coordinate_added"] > 0
    assert augmented.diagnostics["selected_pool_index"] == old.diagnostics["selected_pool_index"]
    assert augmented.diagnostics["posterior_prediction_points"] == old.diagnostics["posterior_prediction_points"]


def test_probit_validation_retention_integral_and_boundary():
    alpha, cutoff, n = .05, 13, 512
    boundary = ndtri(alpha)
    result = candidates._posterior_validation_retention(
        [boundary, boundary+1e-6, -30., 30., -1.7],
        [0., 0., 0., 0., .8], alpha, cutoff, n)
    assert result[0] == pytest.approx(binom.cdf(cutoff, n, alpha))
    np.testing.assert_array_equal(result[1:4], [0., 1., 0.])
    sigma = np.sqrt(.8)
    expected = quad(lambda z: norm.pdf(z) * binom.cdf(cutoff, n, ndtr(-1.7+sigma*z)),
                    -np.inf, (boundary+1.7)/sigma, epsabs=1e-10)[0]
    assert result[4] == pytest.approx(expected, abs=1e-5)
    np.testing.assert_array_equal(
        candidates._posterior_validation_retention([-3., -1.], [0., 1.],
                                                   alpha, -1, n), [0., 0.])


def test_model_retained_hypervolume_gain_and_coordinate_cap():
    means = np.array([[.2, .8], [.8, .2]])
    retention = np.array([.5, .25])
    baseline = candidates._model_terminal_set(means[:1], retention[:1], [1., 1.], 1)
    assert baseline == [0]
    gain = _marginal_gains(means[None, :, :], retention[None, :], baseline,
                           [1., 1.])[1]
    explicit = (expected_hypervolume_2d(means[None], retention[None], [1., 1.])
                - expected_hypervolume_2d(means[None, :1], retention[None, :1], [1., 1.]))
    assert gain == pytest.approx(.035)
    assert gain == pytest.approx(explicit)
    np.testing.assert_array_equal(candidates._coordinate_retained_indices(
        4, [0., .1, .1, 0., 1., .8, .8], cap=6), [0, 1, 2, 3, 4, 5])
    np.testing.assert_array_equal(candidates._coordinate_retained_indices(
        4, [0., .1, .1, 0., 1., .8, .8], cap=3), [1, 2, 0])
