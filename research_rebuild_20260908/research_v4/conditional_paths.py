"""One-observation conditional paths under fixed Gaussian working models."""

import numpy as np
from scipy.stats import truncnorm


def gaussian_condition_paths(base_paths, covariance, action_index, observation,
                              noise_variance, rng, *, standard_normals=None):
    """Condition paths (S,N) on one noisy scalar objective observation.

    Base paths already contain the working mean. The supplied covariance is
    latent function covariance, and noise_variance is single-response variance.
    Optional standard normals have shape (S,) and must be independent of the
    base paths; supplying them permits shared integration draws across actions.
    """
    paths = np.asarray(base_paths, dtype=float)
    covariance = np.asarray(covariance, dtype=float)
    normals = (rng.standard_normal(len(paths)) if standard_normals is None
               else np.asarray(standard_normals, dtype=float))
    gain = covariance[:, action_index]/(covariance[action_index, action_index]+noise_variance)
    innovation = observation-paths[:, action_index]-np.sqrt(noise_variance)*normals
    return paths+innovation[:, None]*gain[None, :]


def probit_condition_paths(base_paths, mean, covariance, action_index, branch, rng, *,
                            auxiliary_normals=None, truncation_uniforms=None):
    """Condition Gaussian latent h paths on one Bernoulli-probit response.

    For B=1{T>0}, T=h(q)+eta and eta~N(0,1) is a mathematical auxiliary,
    not physical constraint-response noise. Replace T by an independent draw
    from its branch-truncated marginal while retaining the Gaussian residual.
    The resulting h paths have the non-Gaussian conditional distribution.

    Optional auxiliary_normals and truncation_uniforms have shape (S,).
    They must be independent of each other and the original base paths.
    """
    if branch not in (0, 1):
        raise ValueError("the Bernoulli branch must be 0 or 1")
    paths = np.asarray(base_paths, dtype=float)
    mean = np.asarray(mean, dtype=float)
    covariance = np.asarray(covariance, dtype=float)
    eta = (rng.standard_normal(len(paths)) if auxiliary_normals is None
           else np.asarray(auxiliary_normals, dtype=float))
    uniforms = (rng.random(len(paths)) if truncation_uniforms is None
                else np.asarray(truncation_uniforms, dtype=float))
    variance_t = covariance[action_index, action_index]+1.
    scale_t = np.sqrt(variance_t)
    cutoff = -mean[action_index]/scale_t
    lower, upper = (-np.inf, cutoff) if branch == 0 else (cutoff, np.inf)
    truncated_t = mean[action_index]+scale_t*truncnorm.ppf(uniforms, lower, upper)
    gain = covariance[:, action_index]/variance_t
    innovation = truncated_t-paths[:, action_index]-eta
    return paths+innovation[:, None]*gain[None, :]
