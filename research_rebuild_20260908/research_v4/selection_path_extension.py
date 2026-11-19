"""Extend selection paths while reproducing the original complete draw prefix."""

import numpy as np

from .conditional_knowledge_gradient import _draw_paths


def replay_extend_selection_paths(objective_means, objective_covariances,
                                   risk_mean, risk_covariance, seed_sequence,
                                   old_paths=128, total_paths=512):
    """Replay the old block, then append independent draws from the same stream.

    A block draws objective 1, objective 2, risk, the two objective auxiliaries,
    the risk auxiliary and truncation uniforms in the historical order. Drawing
    a larger block directly would shift later quantities and lose the prefix.
    The returned five arrays can be passed as conditional_path_kg selection_draws.
    """
    if not 0 < old_paths <= total_paths:
        raise ValueError("the extension must retain a positive original path block")
    means, covariances, mean_h, covariance_h = map(np.asarray, (
        objective_means, objective_covariances, risk_mean, risk_covariance))
    rng = np.random.default_rng(seed_sequence)

    def draw_block(count):
        return {
            "base_objectives": np.stack([
                _draw_paths(means[:, j], covariances[j], rng, count) for j in range(2)], axis=2),
            "base_risk": _draw_paths(mean_h, covariance_h, rng, count),
            "objective_auxiliary": rng.standard_normal((count, 2)),
            "risk_auxiliary": rng.standard_normal(count),
            "risk_truncation_uniforms": rng.random(count),
        }

    original = draw_block(old_paths)
    if total_paths == old_paths:
        return original
    extension = draw_block(total_paths-old_paths)
    return {key: np.concatenate((values, extension[key]), axis=0) for key, values in original.items()}
