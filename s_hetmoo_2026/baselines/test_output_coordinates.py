"""Regression tests for the output-coordinate bugs found in the adapter review.

Run these tests in the server environment before submitting affected experiments.
They use fixed GP parameters or an injected fit failure, not performance trials.
"""

import copy
import pickle

import numpy as np
import pytest
import torch
from botorch.acquisition.multi_objective.logei import qLogNoisyExpectedHypervolumeImprovement
from botorch.acquisition.multi_objective.objective import GenericMCMultiOutputObjective
from botorch.models import ModelListGP, SingleTaskGP
from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
from botorch.models.transforms.outcome import Standardize
from botorch.sampling.base import MCSampler

from baselines.sota_baselines import (
    BaselineFitError,
    SAASBOCMOOBaseline,
    _negate_objectives,
    _saas_gp_with_cached_samples,
    _single_task_gp_with_cached_state,
)


def _fixed_gp(X, Y, mean=0.3):
    model = SingleTaskGP(X, Y, outcome_transform=Standardize(m=1))
    model.mean_module.initialize(constant=mean)
    model.covar_module.initialize(lengthscale=0.31)
    model.likelihood.initialize(noise=0.08)
    model.eval()
    return model


@pytest.mark.parametrize("local_subset", [False, True])
def test_cached_gp_matches_dense_conditioning_in_saved_coordinates(local_subset):
    """Detect stale Standardize buffers with new targets in incompatible units."""
    X_old = torch.tensor([[0.0], [0.2], [0.4], [0.6]], dtype=torch.double)
    Y_old = torch.tensor([[5.0], [5.5], [6.0], [7.0]], dtype=torch.double)
    old = _fixed_gp(X_old, Y_old)
    X = torch.cat([X_old, torch.tensor([[0.8], [1.0]], dtype=torch.double)])
    Y = torch.cat([Y_old, torch.tensor([[24.0], [32.0]], dtype=torch.double)])
    if local_subset:
        # A moving trust-region neighborhood changes both members and scale.
        X, Y = X[2:], Y[2:]
    current = _single_task_gp_with_cached_state(X, Y, copy.deepcopy(old.state_dict()))
    current.eval()
    query = torch.tensor([[0.1], [0.5], [0.9]], dtype=torch.double)
    with torch.no_grad():
        center = old.outcome_transform.means.reshape(())
        scale = old.outcome_transform.stdvs.reshape(())
        y_std = ((Y - center) / scale).squeeze(-1)
        trend = old.mean_module.constant.reshape(())
        K = old.covar_module(X).to_dense() + old.likelihood.noise.reshape(()) * torch.eye(len(X), dtype=torch.double)
        cross = old.covar_module(query, X).to_dense()
        expected_mean = center + scale * (trend + cross @ torch.linalg.solve(K, y_std - trend))
        expected_var = scale.square() * (
            old.covar_module(query).to_dense().diag()
            - (cross * torch.linalg.solve(K, cross.T).T).sum(dim=1)
        )
        posterior = current.posterior(query)
    torch.testing.assert_close(current.train_targets, y_std)
    torch.testing.assert_close(posterior.mean.squeeze(-1), expected_mean, atol=1e-7, rtol=1e-7)
    torch.testing.assert_close(posterior.variance.squeeze(-1), expected_var, atol=1e-7, rtol=1e-7)


class _MeanSampler(MCSampler):
    """Deterministic samples make the acquisition-coordinate comparison exact."""

    def forward(self, posterior):
        return posterior.mean.unsqueeze(0).expand(self.sample_shape + posterior.mean.shape)

    def _update_base_samples(self, posterior, base_sampler):
        # qLogNEHVI calls this MCSampler hook when adding candidate points to
        # the baseline. Mean samples have no random base samples to transfer:
        # shared inputs already receive the same deterministic posterior means.
        return None


def test_qlog_objective_negation_matches_consistently_negated_gp():
    """Nonzero outcome means must reverse sign together with the objectives."""
    X = torch.tensor([[0.0], [0.3], [0.7], [1.0]], dtype=torch.double)
    Y = torch.tensor([[10.0, 23.0], [11.0, 21.0], [13.0, 19.0], [14.0, 18.0]], dtype=torch.double)
    positive = ModelListGP(*[_fixed_gp(X, Y[:, k:k + 1]) for k in range(2)])
    negative = ModelListGP(*[_fixed_gp(X, -Y[:, k:k + 1], mean=-0.3) for k in range(2)])
    query = torch.tensor([[[0.15]], [[0.5]], [[0.85]]], dtype=torch.double)
    kwargs = dict(ref_point=[-20.0, -30.0], X_baseline=X, prune_baseline=False, cache_root=False)
    acq_transformed = qLogNoisyExpectedHypervolumeImprovement(
        model=positive, objective=GenericMCMultiOutputObjective(_negate_objectives),
        sampler=_MeanSampler(torch.Size([2])), **kwargs,
    )
    acq_negative = qLogNoisyExpectedHypervolumeImprovement(
        model=negative, sampler=_MeanSampler(torch.Size([2])), **kwargs,
    )
    with torch.no_grad():
        ppos, pneg = positive.posterior(query), negative.posterior(query)
        torch.testing.assert_close(pneg.mean, -ppos.mean)
        torch.testing.assert_close(pneg.variance, ppos.variance)
        torch.testing.assert_close(acq_transformed(query), acq_negative(query), atol=1e-8, rtol=1e-8)


def test_saas_draw_transfer_matches_raw_unit_full_data_conditioning():
    """Detect old/subsample SAAS draws loaded into a new Standardize space."""
    X = torch.tensor([[0.0, 0.1], [0.2, 0.3], [0.4, 0.6], [0.7, 0.8], [1.0, 0.9]], dtype=torch.double)
    Y = torch.tensor([[5.0], [6.0], [7.0], [25.0], [30.0]], dtype=torch.double)
    subset = SaasFullyBayesianSingleTaskGP(X[:3], Y[:3], outcome_transform=Standardize(m=1))
    raw = SaasFullyBayesianSingleTaskGP(X, Y, outcome_transform=None)
    samples = {
        "mean": torch.tensor([0.3, -0.1], dtype=torch.double),
        "outputscale": torch.tensor([1.1, 1.7], dtype=torch.double),
        "noise": torch.tensor([0.2, 0.3], dtype=torch.double),
        "lengthscale": torch.tensor([[[0.2, 0.7]], [[0.6, 0.3]]], dtype=torch.double),
    }
    original = copy.deepcopy(samples)
    source_mean, source_std = subset.outcome_transform.means, subset.outcome_transform.stdvs
    full = _saas_gp_with_cached_samples(X, Y, samples, subset.outcome_transform.state_dict())
    raw.load_mcmc_samples({
        "mean": samples["mean"] * source_std.reshape(()) + source_mean.reshape(()),
        "outputscale": samples["outputscale"] * source_std.reshape(()).square(),
        "noise": samples["noise"] * source_std.reshape(()).square(),
        "lengthscale": samples["lengthscale"].clone(),
    })
    raw.eval()
    query = torch.tensor([[0.1, 0.2], [0.5, 0.7], [0.9, 0.8]], dtype=torch.double)
    with torch.no_grad():
        pfull, praw = full.posterior(query), raw.posterior(query)
        torch.testing.assert_close(pfull.mean, praw.mean, atol=1e-7, rtol=1e-7)
        torch.testing.assert_close(pfull.variance, praw.variance, atol=1e-7, rtol=1e-7)
        raw_noise = full.likelihood.noise * full.outcome_transform.stdvs.reshape(()).square()
        torch.testing.assert_close(raw_noise, raw.likelihood.noise)
    for key in original:
        torch.testing.assert_close(samples[key], original[key])


def test_failed_nuts_fit_is_reported_and_preserves_consumed_responses(monkeypatch):
    """A failed scheduled fit must not return a fabricated successful run."""
    from benchmarks.synthetic_suite import build_synthetic_suite

    def fail_nuts(*args, **kwargs):
        raise RuntimeError("injected NUTS failure")

    monkeypatch.setattr("botorch.fit.fit_fully_bayesian_model_nuts", fail_nuts)
    problem = build_synthetic_suite()["Het-RZDT1"]
    with pytest.raises(BaselineFitError, match="injected NUTS failure") as caught:
        SAASBOCMOOBaseline(problem, total_budget=12).run(seed=101)
    error = caught.value
    assert error.diagnostics["observed_evals"] == 3
    assert error.diagnostics["output_index"] == 0
    assert error.observed_x.shape == (3, problem.dim)
    assert error.observed_y.shape == (3, 3)
    assert np.all(np.isfinite(error.observed_y))
    # ProcessPoolExecutor returns exceptions through pickle; failure evidence
    # must survive that same transfer to the shard's collector.
    transferred = pickle.loads(pickle.dumps(error))
    assert transferred.diagnostics == error.diagnostics
    np.testing.assert_array_equal(transferred.observed_y, error.observed_y)
