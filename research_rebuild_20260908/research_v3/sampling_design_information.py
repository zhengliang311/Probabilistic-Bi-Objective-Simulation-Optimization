"""Exact information geometry for a fixed, nonrepeating sampling design.

Only public quarter-grid features and positive scales in units of 1/400 enter.
The greedy rule maximizes each determinant increment, not the final subset
determinant or prediction quality globally. No observations, objectives,
parameter values, random generators or file access are used in this module.
The caller owns persistence, execution deadlines and source authentication.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction as F
import hashlib
import json
import math

INITIAL_KEYS = (0, 4, 20, 100, 500, 2500)


def _exact(value):
    if isinstance(value, F):
        return value
    if type(value) in (int, str):
        return F(value)
    raise TypeError('Use Fraction, integer or rational-string public inputs')


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode('utf-8')).hexdigest()


def _matrix_strings(matrix):
    return [[str(v) for v in row] for row in matrix]


def matrix_hash(matrix):
    """SHA256 of compact JSON containing the matrix's exact string entries."""
    return _digest(_matrix_strings(matrix))


def _divide(numerator, denominator):
    quotient, remainder = divmod(numerator, denominator)
    if remainder:
        raise ArithmeticError('Fraction-free elimination lost exact divisibility')
    return quotient


def integer_determinant(matrix):
    """Bareiss determinant with exact row pivots; includes singular matrices."""
    a = [list(row) for row in matrix]
    n = len(a)
    if any(len(row) != n or any(type(x) is not int for x in row) for row in a):
        raise TypeError('Use a square integer matrix')
    if not n:
        return 1
    sign, previous = 1, 1
    for k in range(n - 1):
        pivot_row = next((i for i in range(k, n) if a[i][k]), None)
        if pivot_row is None:
            return 0
        if pivot_row != k:
            a[k], a[pivot_row] = a[pivot_row], a[k]
            sign = -sign
        pivot = a[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                a[i][j] = _divide(pivot * a[i][j] - a[i][k] * a[k][j], previous)
            a[i][k] = 0
        previous = pivot
    return sign * a[-1][-1]


def integer_adjugate(matrix):
    """Fraction-free Gauss--Jordan on an SPD integer matrix, with full check.

    Positive pivots are the successive leading principal determinants. At the
    end the left block is det(A) I and the right block is adj(A). The returned
    product identity is checked directly, independently of the divisions.
    """
    original = tuple(tuple(row) for row in matrix)
    n = len(original)
    if not n or any(len(row) != n or any(type(x) is not int for x in row) for row in original):
        raise TypeError('Use a nonempty square integer matrix')
    if any(original[i][j] != original[j][i] for i in range(n) for j in range(n)):
        raise ValueError('Information matrix must be symmetric')
    a = [list(row) + [int(i == j) for j in range(n)] for i, row in enumerate(original)]
    previous = 1
    for k in range(n):
        pivot = a[k][k]
        if pivot <= 0:
            raise ValueError('The selected public design is not full rank and positive definite')
        for i in range(n):
            if i == k:
                continue
            factor = a[i][k]
            for j in range(2 * n):
                if j != k:
                    a[i][j] = _divide(pivot * a[i][j] - factor * a[k][j], previous)
            a[i][k] = 0
        previous = pivot
    determinant = previous
    adjugate = tuple(tuple(row[n:]) for row in a)
    if any(a[i][j] != determinant * int(i == j) for i in range(n) for j in range(n)):
        raise ArithmeticError('Fraction-free left block is not determinant times identity')
    if any(adjugate[i][j] != adjugate[j][i] for i in range(n) for j in range(n)):
        raise ArithmeticError('Adjugate lost symmetry')
    if any(sum(original[i][k] * adjugate[k][j] for k in range(n)) != determinant * int(i == j)
           for i in range(n) for j in range(n)):
        raise ArithmeticError('A times adj(A) does not equal det(A) times identity')
    return determinant, adjugate


@dataclass(frozen=True)
class PublicInformation:
    features: tuple
    scales: tuple
    integer_features: tuple = field(init=False)
    integer_scales: tuple = field(init=False)
    lcm_scale_squares: int = field(init=False)
    public_identity: str = field(init=False)
    _monomials: tuple = field(init=False, repr=False)
    _upper_positions: tuple = field(init=False, repr=False)

    def __post_init__(self):
        phi = tuple(tuple(_exact(v) for v in row) for row in self.features)
        scales = tuple(_exact(v) for v in self.scales)
        if not phi or not 1 <= len(phi[0]) <= 6 or len(scales) != len(phi):
            raise ValueError('Use one positive known scale for each one-to-six-dimensional feature row')
        p = len(phi[0])
        if any(len(row) != p or row[0] != 1 or any(v < 0 or v > 1 or (4 * v).denominator != 1 for v in row)
               for row in phi):
            raise ValueError('Features must start with one and lie on the public quarter grid in [0,1]')
        if any(s <= 0 or (400 * s).denominator != 1 for s in scales):
            raise ValueError('Known scales must be positive integer multiples of 1/400')
        integer_phi = tuple(tuple(int(4 * v) for v in row) for row in phi)
        integer_scales = tuple(int(400 * s) for s in scales)
        positions = tuple((i, j) for i in range(p) for j in range(i, p))
        monomials = tuple(tuple((k, f[i] * f[j] * (1 if i == j else 2))
                               for k, (i, j) in enumerate(positions) if f[i] and f[j]) for f in integer_phi)
        object.__setattr__(self, 'features', phi)
        object.__setattr__(self, 'scales', scales)
        object.__setattr__(self, 'integer_features', integer_phi)
        object.__setattr__(self, 'integer_scales', integer_scales)
        object.__setattr__(self, 'lcm_scale_squares', math.lcm(*(s * s for s in integer_scales)))
        object.__setattr__(self, '_upper_positions', positions)
        object.__setattr__(self, '_monomials', monomials)
        object.__setattr__(self, 'public_identity', _digest(self.as_dict(include_identity=False)))

    @property
    def design_count(self):
        return len(self.features)

    @property
    def rank(self):
        return len(self.features[0])

    def as_dict(self, include_identity=True):
        record = {'features': _matrix_strings(self.features), 'scales': [str(s) for s in self.scales],
                  'feature_integer_unit': 4, 'scale_integer_unit': 400}
        if include_identity:
            record['public_identity'] = self.public_identity
        return record


def validate_keys(public, keys, *, complete=False):
    keys = tuple(keys)
    if (any(type(k) is not int or not 0 <= k < public.design_count for k in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError('Sampling keys must be distinct valid complete integer keys')
    if complete and len(keys) != public.design_count:
        raise ValueError('A full public order must contain every design exactly once')
    return keys


def _information_matrix(public, keys):
    matrix = [[0] * public.rank for _ in range(public.rank)]
    for key in keys:
        _add_design(public, matrix, key)
    return matrix


def _add_design(public, matrix, key):
    f = public.integer_features[key]
    weight = 10000 * (public.lcm_scale_squares // public.integer_scales[key] ** 2)
    for i in range(public.rank):
        for j in range(i, public.rank):
            value = weight * f[i] * f[j]
            matrix[i][j] += value
            if i != j:
                matrix[j][i] += value


def _quadratics(public, adjugate, keys):
    entries = tuple(adjugate[i][j] for i, j in public._upper_positions)
    for key in keys:
        yield key, sum(entries[j] * coefficient for j, coefficient in public._monomials[key])


class GreedyInformationSequence:
    """One exact greedy path. Each step commits only after its checks pass."""

    def __init__(self, public, initial_keys=INITIAL_KEYS):
        if not isinstance(public, PublicInformation):
            raise TypeError('Use a public features/scales information object')
        keys = validate_keys(public, initial_keys)
        if len(keys) != public.rank:
            raise ValueError('The prescribed initialization contains exactly rank many designs')
        matrix = _information_matrix(public, keys)
        determinant, adjugate = integer_adjugate(matrix)
        self.public = public
        self._keys = list(keys)
        self._selected = set(keys)
        self._matrix = matrix
        self._determinant = determinant
        self._adjugate = adjugate
        self.candidate_scores_evaluated = 0
        self.steps_completed = 0

    @property
    def selected_keys(self):
        return tuple(self._keys)

    @property
    def keys(self):
        return self.selected_keys

    def state_record(self):
        return {'public_identity': self.public.public_identity, 'sampling_keys': list(self._keys),
                'budget': len(self._keys), 'steps_completed': self.steps_completed,
                'candidate_scores_evaluated': self.candidate_scores_evaluated,
                'integer_matrix_exact': _matrix_strings(self._matrix),
                'integer_adjugate_exact': _matrix_strings(self._adjugate),
                'integer_determinant_exact': str(self._determinant),
                'matrix_sha256': matrix_hash(self._matrix),
                'lcm_scale_squares_exact': str(self.public.lcm_scale_squares),
                'adjugate_identity_verified': True}

    def step(self):
        public = self.public
        before = len(self._keys)
        if before == public.design_count:
            raise StopIteration('Every public design has already been selected')
        remaining = (key for key in range(public.design_count) if key not in self._selected)
        best = second = None
        ties = []
        count = 0
        for key, numerator in _quadratics(public, self._adjugate, remaining):
            denominator = public.integer_scales[key] ** 2
            if numerator <= 0:
                raise ArithmeticError('A nonzero public direction has nonpositive information')
            score = numerator, denominator
            count += 1
            comparison = 1 if best is None else numerator * best[1] - best[0] * denominator
            if comparison > 0:
                second = best
                best = score
                ties = [key]
            elif comparison == 0:
                ties.append(key)
            elif second is None or numerator * second[1] > second[0] * denominator:
                second = score
        if count != public.design_count - before:
            raise ArithmeticError('The complete remaining candidate set was not scored')
        winner = ties[0]  # Complete keys were enumerated in increasing order.
        matrix = [row[:] for row in self._matrix]
        _add_design(public, matrix, winner)
        determinant, adjugate = integer_adjugate(matrix)
        factor = F(10000 * public.lcm_scale_squares, self._determinant)
        best_exact = factor * F(*best)
        if determinant * best_exact.denominator != self._determinant * (best_exact.denominator + best_exact.numerator):
            raise ArithmeticError('Matrix determinant increment identity failed')
        runner_up = best if len(ties) > 1 else second
        record = {'public_identity': public.public_identity, 'step_index': self.steps_completed + 1,
                  'selected_key': winner, 'budget_before': before, 'budget_after': before + 1,
                  'candidates_evaluated': count,
                  'cumulative_candidates_evaluated': self.candidate_scores_evaluated + count,
                  'winning_score_exact': str(best_exact),
                  'winning_rank_score_exact': str(F(*best)),
                  'winning_tie_keys': ties, 'tie_count': len(ties),
                  'runner_up_score_exact': None if runner_up is None else str(factor * F(*runner_up)),
                  'second_distinct_score_exact': None if second is None else str(factor * F(*second)),
                  'determinant_before_exact': str(self._determinant),
                  'determinant_after_exact': str(determinant),
                  'determinant_ratio_exact': str(F(determinant, self._determinant)),
                  'matrix_before_sha256': matrix_hash(self._matrix), 'matrix_after_sha256': matrix_hash(matrix),
                  'adjugate_identity_verified': True, 'determinant_update_verified': True,
                  'score_scope': 'exact whitened determinant increment; no claim of global subset optimality'}
        self._keys.append(winner)
        self._selected.add(winner)
        self._matrix, self._determinant, self._adjugate = matrix, determinant, adjugate
        self.steps_completed += 1
        self.candidate_scores_evaluated += count
        return record


def _statistics(values):
    minimum, maximum = min(values), max(values)
    return {'minimum_exact': str(minimum), 'mean_exact': str(sum(values, F(0)) / len(values)),
            'maximum_exact': str(maximum),
            'minimum_keys': [i for i, value in enumerate(values) if value == minimum],
            'maximum_keys': [i for i, value in enumerate(values) if value == maximum]}


def diagnose_design(public, sampling_keys):
    """Reconstruct from keys; retain all physical and whitened variances."""
    keys = validate_keys(public, sampling_keys)
    if len(keys) < public.rank:
        raise ValueError('Insufficient selected points for a full-rank information matrix')
    integer_matrix = _information_matrix(public, keys)
    determinant, adjugate = integer_adjugate(integer_matrix)
    scale = public.lcm_scale_squares
    matrix = tuple(tuple(F(v, scale) for v in row) for row in integer_matrix)
    covariance = tuple(tuple(F(scale * v, determinant) for v in row) for row in adjugate)
    if any(sum((matrix[i][k] * covariance[k][j] for k in range(public.rank)), F(0)) != int(i == j)
           for i in range(public.rank) for j in range(public.rank)):
        raise ArithmeticError('Exact information/covariance product failed')
    h = tuple(F(scale * value, 16 * determinant)
              for _, value in _quadratics(public, adjugate, range(public.design_count)))
    ell = tuple(value / s**2 for value, s in zip(h, public.scales))
    trace = sum((ell[key] for key in keys), F(0))
    if any(value <= 0 for value in h) or any(not 0 < ell[key] <= 1 for key in keys) or trace != public.rank:
        raise ArithmeticError('Positive prediction variance or in-sample hat identity failed')
    m00 = sum((1 / public.scales[key]**2 for key in keys), F(0))
    if matrix[0][0] != m00:
        raise ArithmeticError('Intercept precision does not equal the sum of inverse scale squares')
    return {'public_identity': public.public_identity, 'budget': len(keys), 'sampling_keys': list(keys),
            'unique_key_count': len(set(keys)), 'rank_exact': public.rank,
            'precision_matrix_exact': _matrix_strings(matrix),
            'covariance_factor_exact': _matrix_strings(covariance),
            'integer_matrix_exact': _matrix_strings(integer_matrix),
            'integer_adjugate_exact': _matrix_strings(adjugate),
            'integer_determinant_exact': str(determinant),
            'determinant_exact': str(F(determinant, scale**public.rank)),
            'lcm_scale_squares_exact': str(scale), 'matrix_sha256': matrix_hash(integer_matrix),
            'inverse_identity_verified': True, 'positive_definite_verified': True,
            'M00_exact': str(m00), 'h_exact': [str(v) for v in h], 'ell_exact': [str(v) for v in ell],
            'h_statistics': _statistics(h), 'ell_statistics': _statistics(ell),
            'hat_trace_exact': str(trace), 'in_sample_mean_hat_exact': str(trace / len(keys)),
            'in_sample_hat_bounds_verified': True,
            'selected_scale_minimum_exact': str(min(public.scales[key] for key in keys)),
            'selected_scale_maximum_exact': str(max(public.scales[key] for key in keys)),
            'residual_degrees': len(keys) - public.rank,
            'variance_multiplier_estimator_squared_cv_exact': None if len(keys) == public.rank else str(F(2, len(keys) - public.rank)),
            'physical_variance_scope': 'h=phi^T M^{-1} phi; physical mean prediction variance divided by v',
            'whitened_scope': 'ell=h/s^2; hat diagonal only for selected sample keys',
            'response_values_read': 0, 'new_simulator_calls': 0}


def principal_minor_psd(matrix):
    """Exact PSD criterion: every nonempty principal minor is nonnegative."""
    matrix = tuple(tuple(_exact(v) for v in row) for row in matrix)
    p = len(matrix)
    if not 1 <= p <= 6 or any(len(row) != p for row in matrix):
        raise ValueError('Use a one-to-six-dimensional square covariance difference')
    if any(matrix[i][j] != matrix[j][i] for i in range(p) for j in range(p)):
        raise ValueError('The covariance difference must be symmetric')
    unit = math.lcm(*(v.denominator for row in matrix for v in row))
    integers = [[int(v * unit) for v in row] for row in matrix]
    records = []
    for mask in range(1, 1 << p):
        indices = [i for i in range(p) if mask & (1 << i)]
        minor = [[integers[i][j] for j in indices] for i in indices]
        value = F(integer_determinant(minor), unit**len(indices))
        records.append({'mask': mask, 'indices': indices, 'determinant_exact': str(value)})
    return {'is_psd': all(F(r['determinant_exact']) >= 0 for r in records),
            'principal_minors': records, 'criterion': 'all_nonempty_principal_minors_nonnegative'}


def compare_designs(old_record, new_record):
    """Same-budget variance comparisons, without upgrading them to dominance."""
    if old_record['public_identity'] != new_record['public_identity'] or old_record['budget'] != new_record['budget']:
        raise ValueError('Compare identical public information and the same budget')
    old = tuple(tuple(F(v) for v in row) for row in old_record['covariance_factor_exact'])
    new = tuple(tuple(F(v) for v in row) for row in new_record['covariance_factor_exact'])
    if len(old) != len(new) or any(len(row) != len(old) for row in (*old, *new)):
        raise ValueError('Covariance factors have inconsistent dimensions')
    difference = tuple(tuple(a - b for a, b in zip(x, y)) for x, y in zip(old, new))
    psd = principal_minor_psd(difference)
    h_old, h_new = [tuple(F(v) for v in record['h_exact']) for record in (old_record, new_record)]
    if not h_old or len(h_old) != len(h_new) or any(v <= 0 for v in (*h_old, *h_new)):
        raise ValueError('The full-domain physical variance arrays must be matched and positive')
    ratios = tuple(b / a for a, b in zip(h_old, h_new))
    return {'public_identity': old_record['public_identity'], 'budget': old_record['budget'],
            'old_matrix_sha256': old_record['matrix_sha256'], 'new_matrix_sha256': new_record['matrix_sha256'],
            'h_pointwise_new_over_old_exact': [str(v) for v in ratios],
            'h_pointwise_ratio_statistics': _statistics(ratios),
            'h_decreased_count': sum(b < a for a, b in zip(h_old, h_new)),
            'h_equal_count': sum(b == a for a, b in zip(h_old, h_new)),
            'h_increased_count': sum(b > a for a, b in zip(h_old, h_new)),
            'h_mean_new_over_old_exact': str(sum(h_new, F(0)) / sum(h_old, F(0))),
            'h_maximum_new_over_old_exact': str(max(h_new) / max(h_old)),
            'determinant_new_over_old_exact': str(F(new_record['determinant_exact']) / F(old_record['determinant_exact'])),
            'covariance_difference_exact': _matrix_strings(difference),
            'covariance_difference_psd': psd['is_psd'], 'principal_minors': psd['principal_minors'],
            'covariance_comparison_scope': 'old M^{-1} minus new M^{-1}; all linear directions only if all principal minors nonnegative',
            'ratio_scope': 'variance ratios, not standard-deviation ratios; ell ratios coincide because scales are fixed',
            'performance_scope': 'public information geometry only; no risk, feasibility, hypervolume or success calculation',
            'response_values_read': 0, 'new_simulator_calls': 0}
