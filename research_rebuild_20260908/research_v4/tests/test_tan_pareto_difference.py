"""Synthetic checks for dominance direction, exact membership and risk filtering."""

import unittest
from types import SimpleNamespace

import numpy as np

from research_v4.analyze_tan_pareto_difference import coverage, score_designs


class ParetoDifferenceTests(unittest.TestCase):
    def test_exact_front_and_worst_missing_extreme(self):
        front = np.asarray([[0., 1.], [1., 0.]])
        self.assertEqual(coverage(front, front)["igd_plus"], 0.)
        result = coverage(front, np.asarray([[0., 1.]]))
        self.assertEqual(result["additive_epsilon"], 1.)
        self.assertEqual(result["per_front_igd_plus_gap"], [0., 1.])

    def test_better_coordinate_does_not_count_as_igd_plus_loss(self):
        result = coverage(np.asarray([[0.5, 0.5]]), np.asarray([[0.4, 0.8]]))
        self.assertAlmostEqual(result["igd_plus"], .3)
        self.assertAlmostEqual(result["additive_epsilon"], .3)

    def test_empty_feasible_set_has_no_finite_distance_score(self):
        result = coverage(np.asarray([[0., 1.]]), np.empty((0, 2)))
        self.assertIsNone(result["igd_plus"])
        self.assertIsNone(result["additive_epsilon"])

    def test_exact_design_membership_and_infeasible_points(self):
        values = {(0,): (0., 1., 0.), (1,): (1., 0., 0.),
                  (2,): (1., .2, 0.), (3,): (-1., -1., 0.)}
        benchmark = SimpleNamespace(mean_response=lambda x: values[x],
                                    violation_probability=lambda x: .2 if x == (3,) else .01,
                                    spec=SimpleNamespace(max_violation_probability=.05))
        result = score_designs([(2,), (3,)], benchmark, ((0,), (1,)))
        self.assertEqual(result["exact_front_hit_count"], 0)
        self.assertEqual(result["feasible_but_globally_dominated_count"], 1)
        self.assertEqual(result["points"][0]["dominating_true_front_design"], [1])
        self.assertEqual(result["true_feasible_count"], 1)
        self.assertGreater(result["igd_plus"], 0.)
        self.assertFalse(result["points"][1]["true_feasible"])


if __name__ == "__main__":
    unittest.main()
