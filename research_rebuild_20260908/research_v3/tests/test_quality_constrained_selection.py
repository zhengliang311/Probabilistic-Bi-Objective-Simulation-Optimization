from fractions import Fraction as F
from itertools import combinations

import numpy as np

from research_v3 import quality_constrained_selection as core
from research_v3.tests.test_model_structure_panel_reference import portfolio_area


def portfolios(keys):
    return [subset for size in range(1, min(3, len(keys))+1)
            for subset in combinations(keys, size)]


def test_small_domain_matches_exhaustive_maxmin_then_HV_and_each_threshold():
    objectives = [('1/10', '4/5'), ('3/10', '11/20'), ('3/5', '1/5'),
                  ('3/10', '11/20'), ('4/5', '9/10'), ('1', '1')]
    all_sets = portfolios(range(len(objectives)))
    h_s = max(portfolio_area(objectives, p) for p in all_sets)
    for counts in ([2, 4, 3, 4, 5, 5], [5, 1, 5, 1, 0, 4], [3]*6):
        for rho in (F(1, 2), F(9, 10), F(1)):
            result = core.select_by_minimum_pass_count(objectives, np.array(counts), 5, h_s, rho)
            target = rho*h_s
            candidates = [(min(counts[k] for k in p), portfolio_area(objectives, p))
                          for p in all_sets if portfolio_area(objectives, p) >= target]
            assert (result['k'], F(result['hypervolume_exact'])) == max(candidates)
            assert result['selected_min_pass_count'] == result['k']
            assert portfolio_area(objectives, result['selected_keys']) == F(result['hypervolume_exact'])
            assert result['exact_hv_optimizations'] == len(result['search_trace'])
            assert len({row['k'] for row in result['search_trace']}) == len(result['search_trace'])
            for row in result['search_trace']:
                eligible = [k for k, c in enumerate(counts) if c >= row['k']]
                expected = max((portfolio_area(objectives, p) for p in portfolios(eligible)), default=F(0))
                assert F(row['hypervolume_exact']) == expected
                assert row['eligible_count'] == len(eligible) and row['meets_target'] == (expected >= target)
            if result['k'] < 5:
                assert result['next_threshold_infeasible'] is True
                assert any(row['k'] == result['k']+1 and not row['meets_target'] for row in result['search_trace'])


def test_zero_reference_is_empty_and_has_no_defined_minimum(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Zero reference needs no HV search')
    monkeypatch.setattr(core, 'optimal_hypervolume', forbidden)
    result = core.select_by_minimum_pass_count([(0, 0)], [3], 4, F(0))
    assert result['selected_keys'] == [] and result['k'] is None
    assert result['selected_min_pass_count'] is None and result['hypervolume_exact'] == '0'
    assert result['search_trace'] == [] and result['exact_hv_optimizations'] == 0


def test_zero_and_all_draws_threshold_endpoints():
    zero = core.select_by_minimum_pass_count([(0, 0)], [0], 4, F(1))
    assert zero['k'] == 0 and zero['selected_keys'] == [0]
    assert zero['next_threshold_infeasible'] is True
    full = core.select_by_minimum_pass_count([(0, 0)], [4], 4, F(1))
    assert full['k'] == 4 and full['selected_min_pass_count'] == 4
    assert full['next_threshold_infeasible'] is None


def test_tie_uses_existing_frontier_rule_without_redundant_points():
    result = core.select_by_minimum_pass_count([(F(1, 2), F(1, 2)), (0, 0)], [4, 4], 4, F(1))
    # The dominated key 0 is not appended to manufacture a smaller full tuple.
    assert result['selected_keys'] == [1] and result['hypervolume_exact'] == '1'
