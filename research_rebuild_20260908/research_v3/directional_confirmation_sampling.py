"""Fresh scalar observations for independent directional-method confirmation."""
from fractions import Fraction as F
import math

import numpy as np

ROOT_ENTROPY = (20260921, 2300921)


def _public_fraction(value):
    if isinstance(value, F) or type(value) in (int, str):
        return F(value)
    raise TypeError('Public features and scales must be exact rationals')


class ConfirmationSampler:
    """Draw each full-domain design once, in ascending order.

    ``normal_source`` is only for deterministic tests. The formal source is a
    PCG64 Generator; ideal independent Gaussian draws remain a model assumption.
    A failed scalar attempt consumes its position and disables this sampler.
    """

    def __init__(self, features, scales, world_index, replication, normal_source=None):
        self._features = tuple(tuple(map(_public_fraction, row)) for row in features)
        self._scales = tuple(map(_public_fraction, scales))
        if (len(self._features) != 3125 or len(self._scales) != 3125 or
                any(len(row) != 6 or row[0] != 1 for row in self._features) or
                any(scale <= 0 for scale in self._scales)):
            raise ValueError('Require 3125 six-feature designs and positive known scales')
        if (type(world_index) is not int or not 0 <= world_index < 3 or
                type(replication) is not int or replication < 0):
            raise ValueError('Require world 0, 1 or 2 and a nonnegative replication')
        self.world_index, self.replication = world_index, replication
        self.seed_entropy = ROOT_ENTROPY+(world_index, replication)
        self.attempted = self.completed = 0
        self.failed, self.failed_key = False, None
        if normal_source is None:
            self._generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(self.seed_entropy)))
            self._normal = self._generator.standard_normal
            self.normal_source_kind = 'numpy_generator_standard_normal'
        else:
            if not callable(normal_source):
                raise TypeError('The test normal source must be callable')
            self._normal = normal_source
            self.normal_source_kind = 'injected_test_source'

    def draw(self, key):
        if self.failed:
            raise RuntimeError('A scalar attempt failed; this sampler cannot be retried')
        if self.completed == 3125:
            raise StopIteration('All 3125 designs have been sampled')
        if type(key) is not int or key != self.completed:
            raise ValueError('Draw each design once in ascending key order')
        self.attempted += 1
        try:
            z = float(self._normal())
            if not math.isfinite(z):
                raise ValueError('The normal source returned a nonfinite value')
            intercept = (F(-11, 20), F(-2, 5), F(-3, 10))[self.world_index]
            coefficients = (intercept, F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50))
            mean = sum((phi*beta for phi, beta in zip(self._features[key], coefficients)), F(0))
            response = float(mean)+float(self._scales[key])*z
            if not math.isfinite(response):
                raise ValueError('The machine response is nonfinite')
        except BaseException:
            self.failed, self.failed_key = True, key
            raise
        self.completed += 1
        return {'key': key, 'standard_normal_hex': z.hex(), 'response_hex': response.hex()}
