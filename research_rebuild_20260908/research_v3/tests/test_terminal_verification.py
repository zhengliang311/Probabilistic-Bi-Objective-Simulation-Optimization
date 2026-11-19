import unittest
from fractions import Fraction
import numpy as np
from scipy.stats import binom

from research_v3.terminal_verification import (
    exact_acceptance, clopper_pearson_lower, verify_frozen_recommendations,
)


class TerminalVerificationTests(unittest.TestCase):
    def test_exact_test_and_cp_interval_agree_for_all_success_counts(self):
        for s in range(121):
            lower = clopper_pearson_lower(s, 120, Fraction(1, 60))
            self.assertEqual(exact_acceptance(s, 120), lower >= .9)
            self.assertEqual(exact_acceptance(s, 120), binom.sf(s - 1, 120, .9) <= 1 / 60)
        self.assertEqual(clopper_pearson_lower(0, 120, .05), 0.)
        self.assertAlmostEqual(clopper_pearson_lower(120, 120, Fraction(1, 60)), (1 / 60) ** (1 / 120))

    def test_nonasymptotic_coverage_by_exact_binomial_enumeration(self):
        # Probability that the lower bound exceeds the true p is bounded by a.
        n, a = 20, .05 / 3
        for p in np.linspace(.01, .99, 41):
            violation = sum(binom.pmf(s, n, p) for s in range(n + 1)
                            if clopper_pearson_lower(s, n, Fraction(1, 60)) > p)
            self.assertLessEqual(violation, a + 1e-12)

    def test_fixed_cost_only_original_indices_and_no_refill(self):
        calls, rows = [], []
        def draw(index, rep):
            calls.append((index, rep))
            return -1. if index == 3 else 1.
        result = verify_frozen_recommendations([3, 8], draw, record=rows.append)
        self.assertEqual(result['original_recommended_indices'], [3, 8])
        self.assertEqual(result['verified_recommended_indices'], [3])
        self.assertEqual(result['external_raw_trajectory_calls'], 240)
        self.assertEqual(result['tail_probability_per_original_slot'], '1/60')
        self.assertEqual(len(set(calls)), 240)
        self.assertEqual(len(rows), 240)

    def test_failures_are_charged_without_retries_and_empty_stays_empty(self):
        count = 0
        def failure(index, rep):
            nonlocal count
            count += 1
            raise RuntimeError('fixture failure')
        result = verify_frozen_recommendations([1], failure)
        self.assertEqual(count, 120)
        self.assertEqual(result['failed_external_calls'], 120)
        self.assertTrue(result['verification_abstained'])
        empty = verify_frozen_recommendations([], failure)
        self.assertEqual(empty['external_raw_trajectory_calls'], 0)
        self.assertEqual(count, 120)

    def test_invalid_original_set_cannot_be_reinterpreted(self):
        for indices in ([1, 1], [1, 2, 3, 4], [1.2], [True]):
            with self.assertRaises(ValueError):
                verify_frozen_recommendations(indices, lambda i, r: -1.)


if __name__ == '__main__':
    unittest.main()
