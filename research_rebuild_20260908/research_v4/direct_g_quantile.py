"""Direct conditional 95th-quantile working model for raw Tan G responses.

One *physical response* contributes one pinball term, including each new
replication at a visited design. The shared Tan basis permits predictions at
unvisited discrete designs. This fit estimates a conditional quantile point,
not a parameter posterior, event probability, or KG acquisition model.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, eye, hstack

from .features import tan_features


_TAU = 0.95


@dataclass(frozen=True)
class DirectGQuantile95:
    coefficients: np.ndarray
    diagnostics: dict

    def predict(self, x):
        """Return only the fitted physical G quantile, with no uncertainty claim."""
        x = np.atleast_2d(np.asarray(x, dtype=float))
        if (x.ndim != 2 or x.shape[1] * 2 + 1 != len(self.coefficients)
                or not np.isfinite(x).all()):
            raise ValueError("finite normalized coordinates of the fitted width are required")
        return {"quantile_95": tan_features(x) @ self.coefficients}


def fit_direct_g_quantile_95(x, designs, g_values, *, penalty=0.001):
    """Fit 1/n sum rho_.95(G_i - phi(x_i)' beta) + penalty ||beta[1:]||_1.

    ``phi`` is the existing Tan intercept, coordinate, and squared-coordinate
    basis. The intercept is unpenalized. The penalty has units of G because
    coordinates are normalized. Each row must be a distinct physical simulator
    response; repeated designs with independent replications retain their
    actual response count. The empirical tail is sparse at this sample size.
    """
    x = np.asarray(x, dtype=float)
    g = np.asarray(g_values, dtype=float)
    if (x.ndim != 2 or not len(x) or g.shape != (len(x),)
            or len(designs) != len(x) or not np.isfinite(x).all()
            or not np.isfinite(g).all()):
        raise ValueError("one finite normalized coordinate and raw G per response are required")
    if not np.isfinite(penalty) or penalty < 0:
        raise ValueError("penalty must be finite and nonnegative")

    # The key is physical design identity, not a rounded feature coordinate.
    seen = {}
    for design, row in zip(designs, x):
        key = tuple(design)
        if key in seen and not np.array_equal(seen[key], row):
            raise ValueError("one physical design has inconsistent normalized coordinates")
        seen[key] = row

    features = tan_features(x)
    n, p = features.shape
    slopes = csr_matrix(features[:, 1:])
    identity = eye(n, format="csr")
    # beta_j = beta_j^+ - beta_j^-; G - phi beta = u - v.
    equations = hstack((csr_matrix(features[:, :1]), slopes, -slopes,
                        identity, -identity), format="csr")
    objective = np.r_[0., np.full(2 * (p - 1), penalty),
                      np.full(n, _TAU / n), np.full(n, (1 - _TAU) / n)]
    result = linprog(objective, A_eq=equations, b_eq=g,
                     bounds=[(None, None)] + [(0, None)] * (len(objective) - 1),
                     method="highs")
    if not result.success:
        raise RuntimeError(f"direct G quantile optimization failed: {result.message}")
    weights = np.r_[result.x[0], result.x[1:p] - result.x[p:2 * p - 1]]
    fitted = features @ weights
    return DirectGQuantile95(weights, {
        "training_responses": n,
        "distinct_designs": len(seen),
        "observed_above_fitted_quantile": int(np.count_nonzero(g > fitted + 1e-10)),
        "pinball_plus_penalty": float(result.fun),
        "penalty": float(penalty),
        "parameter_uncertainty": "not_estimated",
    })
