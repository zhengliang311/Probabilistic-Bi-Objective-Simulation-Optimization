"""One-observation information value for a fixed finite posterior support.

The empirical prior is uniform over joint latent objective/risk particles.
Only their probabilities change after a Gaussian x Bernoulli observation;
kernel parameters and the supplied single-response noise variances stay fixed.
This is a discrete working-posterior calculation, not conditional GP refitting.
"""

from time import perf_counter

import numpy as np
from scipy.special import logsumexp, xlogy
from scipy.stats import binom

from .terminal import expected_hypervolume_2d, greedy_terminal_selection


def _observation_weights(objectives, probabilities, noise_variances, observation):
    """Posterior probabilities from exactly one (Y1, Y2, B) observation."""
    observation = np.asarray(observation)
    log_likelihood = -.5*np.sum(
        (observation[:2]-objectives)**2/noise_variances
        + np.log(2*np.pi*noise_variances), axis=1)
    b = observation[2]
    log_likelihood += xlogy(b, probabilities) + xlogy(1-b, 1-probabilities)
    return np.exp(log_likelihood-logsumexp(log_likelihood))


def finite_particle_kg(objectives, probabilities, noise_variances, action_indices,
                       reference, rng, *, n_fantasies=8, max_selected=8,
                       n_validation=512, alpha=.05, delta=.05,
                       fantasy_observations=None):
    """Approximate information value with a common pool and terminal solver.

    Inputs have shapes (S,N,2), (S,N), (N,2), and (A,), respectively. An action
    acquires one complete response. Default fantasies share parent-particle
    indices, standard normals and uniforms across actions, retaining each
    action's own predictive marginal. External fantasies may instead be
    supplied as (F,A,3), with binary violation indicators in the last column.

    Returned negative estimates are retained. Greedy terminal optimization,
    finite support and Monte Carlo integration each remain approximations.
    Self-generated fantasies are exact for the empirical prior; they need not
    represent information value under the continuous working posterior.
    """
    started = perf_counter()
    points = np.asarray(objectives, dtype=float)
    risks = np.asarray(probabilities, dtype=float)
    noise = np.asarray(noise_variances, dtype=float)
    actions = np.asarray(action_indices, dtype=int)
    if (points.ndim != 3 or points.shape[-1] != 2 or risks.shape != points.shape[:2]
            or noise.shape != (points.shape[1], 2) or np.any(noise <= 0)
            or not np.isfinite(noise).all() or n_fantasies < 1):
        raise ValueError("expected (S,N,2) means, (S,N) risks, positive (N,2) response variances and fantasies")
    n_particles = len(points)
    if fantasy_observations is None:
        parents = rng.integers(n_particles, size=n_fantasies)
        normals = rng.standard_normal((n_fantasies, 2))
        uniforms = rng.random(n_fantasies)
        observations = np.empty((n_fantasies, len(actions), 3))
        for position, action in enumerate(actions):
            observations[:, position, :2] = points[parents, action] + normals*np.sqrt(noise[action])
            observations[:, position, 2] = uniforms < risks[parents, action]
        source = "empirical_prior"
    else:
        observations = np.asarray(fantasy_observations, dtype=float)
        if (observations.shape != (n_fantasies, len(actions), 3)
                or not np.isfinite(observations).all()
                or not np.isin(observations[:, :, 2], (0, 1)).all()):
            raise ValueError("external fantasies must have shape (F,A,3) with binary B")
        parents = None
        source = "external"
    settings = dict(max_selected=max_selected, n_validation=n_validation, alpha=alpha, delta=delta)
    before_baseline = perf_counter()
    baseline = greedy_terminal_selection(points, risks, reference, **settings)
    baseline_utility = float(baseline.utility_trajectory[-1])
    baseline_seconds = perf_counter()-before_baseline
    incumbent_points = points[:, baseline.indices]
    incumbent_risks = risks[:, baseline.indices]
    incumbent_retention = ((incumbent_risks <= alpha)
                           * binom.cdf(baseline.cutoff, n_validation, incumbent_risks))
    results = []
    for position, action in enumerate(actions):
        before_action = perf_counter()
        utilities, incumbent_utilities, selected, ess, maximum, generating_weight = [], [], [], [], [], []
        for fantasy in range(n_fantasies):
            posterior = _observation_weights(points[:, action], risks[:, action], noise[action],
                                             observations[fantasy, position])
            answer = greedy_terminal_selection(points, risks, reference,
                                                particle_weights=posterior, **settings)
            utilities.append(float(answer.utility_trajectory[-1]))
            incumbent_utilities.append(expected_hypervolume_2d(
                incumbent_points, incumbent_retention, reference, particle_weights=posterior))
            selected.append(answer.indices.tolist())
            ess.append(float(1./np.sum(posterior**2)))
            maximum.append(float(posterior.max()))
            if parents is not None:
                generating_weight.append(float(posterior[parents[fantasy]]))
        decision_gains = np.asarray(utilities)-incumbent_utilities
        results.append(dict(
            action_index=int(action), kg=float(np.mean(utilities)-baseline_utility),
            posterior_utilities=utilities, posterior_indices=selected,
            fantasy_observations=observations[:, position].tolist(), ess=ess,
            max_particle_weight=maximum,
            generating_particle_weight=generating_weight if parents is not None else None,
            incumbent_posterior_utilities=incumbent_utilities,
            decision_gains=decision_gains.tolist(), kg_control_variate=float(decision_gains.mean()),
            kg_standard_error=(float(np.std(utilities, ddof=1)/np.sqrt(n_fantasies))
                               if n_fantasies > 1 else None),
            decision_gain_standard_error=(float(np.std(decision_gains, ddof=1)/np.sqrt(n_fantasies))
                                          if n_fantasies > 1 else None),
            seconds=perf_counter()-before_action))
    return dict(
        baseline_utility=baseline_utility, baseline_indices=baseline.indices.tolist(),
        validation_cutoff=int(baseline.cutoff), n_particles=n_particles,
        n_fantasies=n_fantasies, fantasy_source=source,
        fantasy_parent_indices=parents.tolist() if parents is not None else None,
        actions=results, baseline_seconds=baseline_seconds, total_seconds=perf_counter()-started)
