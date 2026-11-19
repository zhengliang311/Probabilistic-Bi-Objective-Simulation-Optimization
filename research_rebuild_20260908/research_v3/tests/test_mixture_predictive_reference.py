"""Deterministic checks; no simulator trajectories or study data are consumed."""
from fractions import Fraction as F
import json

import mpmath as mp
import pytest

from research_v3.mixture_predictive_reference import MixturePredictiveReferenceLearner


def _model(count=6, **kwargs):
    settings = dict(theta_bounds=(F(-1), F(1)), variance_multiplier_bounds=(F(1, 2), F(2)),
                    max_boxes=8, max_profile_evaluations=32)
    settings.update(kwargs)
    return MixturePredictiveReferenceLearner((F(0),) * count, (F(1),) * count,
        tuple((F(i + 1, count + 2), F(count + 1 - i, count + 2)) for i in range(count)), **settings)


def _mp(value):
    value = F(value)
    return mp.mpf(value.numerator) / value.denominator


def test_public_nodes_only_define_prediction_and_reservation_is_strict():
    model = _model(max_boxes=1, max_profile_evaluations=1)
    assert len(model.prediction_nodes) == 15
    assert {theta for theta, _ in model.prediction_nodes} == {F(-1), F(-1, 2), F(0), F(1, 2), F(1)}
    assert {variance for _, variance in model.prediction_nodes} == {F(1, 2), F(5, 4), F(2)}
    assert model.outer_boxes == (model.domain,)
    prepared = model.prepare(0)
    assert [F(weight) for weight in prepared['prediction_weights']] == [F(1, 15)] * 15
    with pytest.raises(RuntimeError):
        model.prepare(1)
    model.observe_interval(0, F(1, 10), F(0))
    assert model.outer_boxes == (model.domain,)
    with pytest.raises(ValueError):
        model.prepare(0)
    with pytest.raises(ValueError):
        model.prepare(True)


@pytest.mark.parametrize('radius', [F(0), F(2, 5)])
def test_response_interval_encloses_direct_high_precision_mixture_at_all_probe_points(radius):
    model = _model()
    prepared = model.prepare(0)
    state = model.observe_interval(0, F(1, 4), radius)
    packet = state['last_predictive_factor']
    lower, upper = map(F, packet['log_h_response_interval'])
    # Independent direct density formula, not the production component minima/maxima.
    with mp.workdps(160):
        for numerator in range(-8, 9):
            response = F(1, 4) + radius * F(numerator, 8)
            h = sum(_mp(weight) / mp.sqrt(_mp(variance)) * mp.exp(-_mp((response - theta)**2 / (2 * variance)))
                    for (theta, variance), weight in zip(model.prediction_nodes, map(F, prepared['prediction_weights'])))
            exact_log_h = mp.log(h)
            assert _mp(lower) <= exact_log_h <= _mp(upper)
        if radius == 0:
            assert _mp(upper - lower) < mp.mpf('1e-65')
    assert packet['weights_used'] == prepared['prediction_weights']
    assert 'predictive_square_loss' not in state['statistics']


def test_pre_response_weights_and_exact_full_history_integer_mass_rule():
    model = _model()
    prior_weights = model.prepare(0)['prediction_weights']
    first = model.observe_interval(0, F(3, 4), F(1, 1000))
    assert first['last_predictive_factor']['weights_used'] == prior_weights
    second_prediction = model.prepare(1)
    assert second_prediction['prediction_weights'] == first['next_prediction_weights']
    second = model.observe_interval(1, F(-1, 4), F(1, 2000))
    assert second['last_predictive_factor']['weights_used'] == second_prediction['prediction_weights']
    losses = [((F(3, 4) - theta)**2 + (F(-1, 4) - theta)**2) / (2 * variance)
              for theta, variance in model.prediction_nodes]
    assert list(map(F, second['node_cumulative_quadratic_losses'])) == losses
    masses = second['next_prediction_integer_masses']
    assert min(masses) >= 0 and max(masses) == 2**48
    assert list(map(F, second['next_prediction_weights'])) == [F(mass, sum(masses)) for mass in masses]
    assert sum(map(F, second['next_prediction_weights']), F(0)) == 1
    with mp.workdps(160):
        scores = [-mp.log(_mp(variance)) - _mp(loss) for (_, variance), loss in zip(model.prediction_nodes, losses)]
        best = max(scores)
        reference_masses = [int(mp.floor(2**48 * mp.exp(score - best))) for score in scores]
    assert masses == reference_masses


def test_profile_sign_denominator_error_and_non_node_witness_survive():
    model = _model()
    witness = (F(1, 100), F(1))  # Neither pair is a prediction node.
    assert witness not in model.prediction_nodes
    radius = F(1, 10000)
    for key in range(6):
        model.prepare(key)
        state = model.observe_interval(key, F(0), radius)
        statistics = state['statistics']
        assert F(statistics['denominator_rounding_error_bound']) == (key + 1) * 2 * radius
        with mp.workdps(160):
            # The full-domain profile has theta*=0 and v*=1/2 for these observations.
            reference = mp.mpf(key + 1) / 2 * mp.log(mp.mpf('.5')) + _mp(statistics['cumulative_log_h_lower']) - _mp(statistics['denominator_rounding_error_bound'])
            lower = _mp(model.profile_lower_bound(model.domain))
            assert lower <= reference and reference - lower < mp.mpf('1e-65')
        # Along zero observations q/f at the witness has each log ratio <=
        # log(sqrt(2)) + (1/100)^2/2; all six prefixes remain below 3.
        assert any(box.theta_low <= witness[0] <= box.theta_high and box.variance_low <= witness[1] <= box.variance_high
                   for box in model.outer_boxes)
        assert state['last_update_work']['profile_evaluations'] <= 32


def test_extreme_exact_response_stays_finite_and_zero_weight_nodes_can_revive():
    model = _model(max_boxes=1, max_profile_evaluations=1)
    extreme = F(10**30)
    model.prepare(0)
    first = model.observe_interval(0, extreme, F(1, 1000000))
    assert any(mass == 0 for mass in first['next_prediction_integer_masses'])
    assert max(first['next_prediction_integer_masses']) == 2**48
    for name in ('component_minima_sum', 'component_maxima_sum'):
        packet = first['last_predictive_factor'][name]
        assert F(packet['scaled_sum_interval'][0]) >= 1
        assert F(packet['log_sum_interval'][0]) <= F(packet['log_sum_interval'][1])
    model.prepare(1)
    second = model.observe_interval(1, -extreme, F(1, 1000000))
    assert any(before == 0 and after > 0 for before, after in zip(first['next_prediction_integer_masses'], second['next_prediction_integer_masses']))
    assert sum(map(F, second['next_prediction_weights']), F(0)) == 1
    # Underflow must not create million-digit Decimal-subnormal Fractions.
    assert len(json.dumps(second)) < 100000
