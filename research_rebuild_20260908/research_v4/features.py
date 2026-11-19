"""Public-coordinate features and kernels for the first Tan model diagnosis."""

import numpy as np
from scipy.spatial.distance import cdist


def tan_features(x):
    """Original constant, first-order and squared normalized coordinates."""
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return np.column_stack((np.ones(len(x)), x, x * x))


def matern52(x, z, lengthscale):
    """Unit-amplitude Matern covariance on normalized ordinal coordinates."""
    x, z = np.atleast_2d(x), np.atleast_2d(z)
    distance = np.sqrt(5.0) * cdist(x / lengthscale, z / lengthscale)
    return (1 + distance + distance * distance / 3) * np.exp(-distance)
