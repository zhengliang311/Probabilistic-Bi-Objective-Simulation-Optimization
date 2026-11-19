"""Synthetic checks only: never draw from the formal new noise namespace."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import math

import pytest
from scipy.stats import binomtest

from research_v3 import sampling_design_performance as module
from research_v3.sampling_design_performance import (
    BUDGETS, METHODS, RHOS, NAMESPACE, CP_KEY, SharedResponseCache,
    exact_conditional_pvalue, holm_adjust, summarize_results,
)


class FakeNormals:
    def __init__(self, values):
        self.values = iter(values)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return next(self.values)


def small_cache(*, world=0, replication=0, normal_source=None):
    if normal_source is None:
        normal_source = FakeNormals((-2., -1., 0., 1., 2.))
    features = [(1, F(k, 4), 0, 0, 0, 0) for k in range(5)]
    scales = [F(k+1, 10) for k in range(5)]
    orders = {METHODS[0]: (4, 2, 0), METHODS[1]: (1, 2, 3)}
    return SharedResponseCache(features, scales, orders, world, replication,
                               budgets=(1, 2, 3), normal_source=normal_source)


def test_injected_source_never_constructs_or_uses_a_formal_rng(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Tests must not initialize the formal generator')
    monkeypatch.setattr(module.np.random, 'Generator', forbidden)
    monkeypatch.setattr(module.np.random, 'SeedSequence', forbidden)
    source = FakeNormals((-2., -1., 0., 1., 2.))
    cache = small_cache(normal_source=source)
    assert source.calls == 0
    records = [cache.draw_next() for _ in cache.union_keys]
    assert source.calls == 5 and cache.complete
    assert [r['key'] for r in records] == [0, 1, 2, 3, 4]
    assert [r['scalar_call_index'] for r in records] == [1, 2, 3, 4, 5]
    assert all(r['normal_source'] == 'injected_test_source' and r['bit_generator'] is None for r in records)
    assert all(r['seed_entropy'] == [20260909, 1300913, 0, 0] for r in records)
    with pytest.raises(StopIteration):
        cache.draw_next()
    assert source.calls == 5


@pytest.mark.parametrize('world, intercept', [(0, F(-11, 20)), (1, F(-2, 5)), (2, F(-3, 10))])
def test_response_hex_reconstructs_exact_public_mean_and_machine_operation(world, intercept):
    cache = small_cache(world=world)
    for key, z in enumerate((-2., -1., 0., 1., 2.)):
        record = cache.draw_next()
        expected = float(intercept + F(3, 50) * F(key, 4)) + float(F(key+1, 10)) * z
        assert record['standard_normal_hex'] == z.hex()
        assert record['response_hex'] == expected.hex()
        assert record['new_scalar_calls'] == 1
        assert not any(name in record for name in ('coefficients', 'mean', 'true_parameter', 'variance'))


def test_same_key_shares_identical_response_but_different_ordinal_keys_do_not_share_noise():
    cache = small_cache()
    records = {r['key']: r for r in [cache.draw_next() for _ in cache.union_keys]}
    views = {(method, n): cache.prefix_view(method, n) for method in METHODS for n in (1, 2, 3)}
    assert tuple(k for k, _ in views[METHODS[0], 3]) == (4, 2, 0)
    assert tuple(k for k, _ in views[METHODS[1], 3]) == (1, 2, 3)
    assert dict(views[METHODS[0], 3])[2].hex() == dict(views[METHODS[1], 3])[2].hex() == records[2]['response_hex']
    assert records[4]['standard_normal_hex'] != records[1]['standard_normal_hex']
    assert isinstance(views[METHODS[0], 1], tuple) and not hasattr(views[METHODS[0], 1], '_responses')
    counts = cache.counts()
    assert counts['scalar_draws_completed'] == 5
    assert counts['prefix_views_created'] == 6
    assert counts['view_response_reads'] == 12
    assert counts['unique_method_key_reads'] == 6
    assert counts['repeated_budget_view_reads'] == 6
    assert counts['distinct_cached_keys_returned'] == 5
    cache.prefix_view(METHODS[0], 1)
    assert cache.counts()['scalar_draws_completed'] == 5
    assert cache.counts()['view_response_reads'] == 13


def test_prefix_cannot_expose_future_or_other_method_or_unfinished_generation():
    cache = small_cache()
    with pytest.raises(RuntimeError):
        cache.prefix_view(METHODS[0], 1)
    for _ in cache.union_keys:
        cache.draw_next()
    assert len(cache.prefix_view(METHODS[0], 1)) == 1
    for method, budget in ((METHODS[0], 4), (METHODS[0], 1.0), ('unapproved_method', 1)):
        with pytest.raises(ValueError):
            cache.prefix_view(method, budget)


def test_unauthorized_out_of_order_and_duplicate_draws_are_denied_without_new_calls():
    source = FakeNormals((0., 0., 0., 0., 0.))
    cache = small_cache(normal_source=source)
    for key in (False, 0.0, -1, 5, 4):
        with pytest.raises(ValueError):
            cache.draw(key)
    assert source.calls == cache.counts()['scalar_calls_attempted'] == 0
    cache.draw(0)
    with pytest.raises(ValueError):
        cache.draw(0)
    assert source.calls == cache.counts()['scalar_calls_attempted'] == 1


@pytest.mark.parametrize('bad_value', [float('nan'), float('inf'), float('-inf')])
def test_failed_normal_call_is_consumed_and_cache_cannot_retry(bad_value):
    source = FakeNormals((bad_value, 0.))
    cache = small_cache(normal_source=source)
    with pytest.raises(ValueError):
        cache.draw_next()
    assert cache.counts()['failed'] and cache.counts()['failed_key'] == 0
    assert cache.counts()['scalar_calls_attempted'] == 1 and cache.counts()['scalar_draws_completed'] == 0
    with pytest.raises(RuntimeError):
        cache.draw_next()
    with pytest.raises(RuntimeError):
        cache.prefix_view(METHODS[0], 1)
    assert source.calls == 1


def test_fake_generator_exception_also_prevents_automatic_repetition():
    def broken():
        raise OSError('synthetic source failure')
    cache = small_cache(normal_source=broken)
    with pytest.raises(OSError):
        cache.draw_next()
    assert cache.counts()['failed'] and cache.counts()['scalar_calls_attempted'] == 1
    with pytest.raises(RuntimeError):
        cache.draw(0)


def test_stream_identity_is_fresh_and_distinct_without_drawing_any_formal_value():
    assert NAMESPACE == (20260909, 1300913) and NAMESPACE != (20260909, 731094)
    caches = [small_cache(world=w, replication=r, normal_source=lambda: 0.) for w in range(3) for r in range(64)]
    assert len({c.stream_id for c in caches}) == 192
    assert all(c.counts()['scalar_calls_attempted'] == 0 for c in caches)


@pytest.mark.parametrize('world, replication', [(-1, 0), (3, 0), (True, 0), (0, -1), (0, 64), (0, 0.0)])
def test_invalid_stream_identity_is_rejected_without_rng(world, replication):
    with pytest.raises(ValueError):
        small_cache(world=world, replication=replication)


def test_public_float_wrong_order_and_invalid_scale_inputs_are_rejected():
    features = [(1, 0, 0, 0, 0, 0)] * 3
    orders = dict(zip(METHODS, ((0, 1, 2), (2, 1, 0))))
    for scales in ((0, 1, 1), (1, 1, -1)):
        with pytest.raises(ValueError):
            SharedResponseCache(features, scales, orders, 0, 0, budgets=(1, 2, 3), normal_source=lambda: 0.)
    with pytest.raises(TypeError):
        SharedResponseCache(features, (1., 1, 1), orders, 0, 0, budgets=(1, 2, 3), normal_source=lambda: 0.)
    bad_orders = dict(orders); bad_orders[METHODS[1]] = (0, 0, 2)
    with pytest.raises(ValueError):
        SharedResponseCache(features, (1, 1, 1), bad_orders, 0, 0, budgets=(1, 2, 3), normal_source=lambda: 0.)


def test_exact_mcnemar_against_probability_order_enumeration_and_scipy():
    for m in range(13):
        for k in range(m + 1):
            actual = exact_conditional_pvalue(k, m-k)
            observed_mass = math.comb(m, k)
            expected = F(sum(math.comb(m, j) for j in range(m+1) if math.comb(m, j) <= observed_mass), 2**m)
            assert actual == expected
            if m:
                assert float(actual) == pytest.approx(binomtest(k, m, .5, alternative='two-sided').pvalue)
    assert exact_conditional_pvalue(0, 0) == 1
    assert exact_conditional_pvalue(64, 0) == F(1, 2**63)
    assert exact_conditional_pvalue(0, 64) == F(1, 2**63)


def test_holm_exact_adjustment_unsorted_ties_and_boundary():
    p = [F(1, 20), F(1, 1000), F(1, 1000), F(1, 3)]
    result = holm_adjust(p)
    assert [F(r['adjusted_p_exact']) for r in result] == [F(1, 10), F(1, 250), F(1, 250), F(1, 3)]
    assert [r['reject'] for r in result] == [False, True, True, False]
    assert holm_adjust([F(1, 180)] * 9)[0]['reject']  # 9/180 equals the declared .05 level.
    assert not holm_adjust([F(1, 179)] * 9)[0]['reject']


def synthetic_panel():
    """Deterministic outcome fixture, never a simulated problem result."""
    rows = []
    for world, replication, n, method in product(range(3), range(64), BUDGETS, METHODS):
        j = METHODS.index(method); b = BUDGETS.index(n)
        empty = (replication + 2*j + world + b) % 13 == 0
        unsafe = not empty and (replication + world + 3*j + b) % 17 == 0
        ratio = F(0) if empty else F((replication*7 + j*11 + b*13 + world*5) % 101, 100)
        h0 = F(world + 2, 5)
        rows.append({'world_index': world, 'replication': replication, 'budget': n, 'method': method,
            'unsafe': unsafe, 'empty': empty, 'accepted_count': 0 if empty else 3,
            'empty_parameter_intersection': empty and replication % 2 == 0,
            'numerical_abstention': empty and replication % 2 == 1,
            'ambiguous_numeric_designs_abstained': 0, 'inference_seconds': .25 + b / 10,
            'feasible_hypervolume_exact': str(ratio*h0), 'relative_hypervolume_exact': str(ratio),
            'feasible_hypervolume_loss_exact': str((1-ratio)*h0),
            'safe_quality_success': {rho: not empty and not unsafe and ratio >= F(rho) for rho in RHOS},
            'nonconverged_design_count': 0, 'missing_finite_lower_count': 0,
            'reliable_point_evaluations': 0 if empty else 3125,
            'complete_risk_grid_design_count': 0 if empty else 3125})
    return rows


def test_complete_synthetic_panel_preserves_all_cells_rhos_pairs_and_only_nine_tests():
    rows = synthetic_panel()
    result = summarize_results(rows)
    assert len(result['cells']) == 18
    assert len(result['paired_method_comparisons']) == 36
    assert len(result['paired_budget_comparisons']) == 48
    assert len(result['primary_rho_09_tests']) == 9
    assert {r['rho'] for r in result['primary_rho_09_tests']} == {'9/10'}
    indexed = {(r['world_index'], r['replication'], r['budget'], r['method']): r for r in rows}
    for cell in result['cells']:
        subset = [r for r in rows if (r['world_index'], r['budget'], r['method']) ==
                  (cell['world_index'], cell['budget'], cell['method'])]
        assert len(subset) == 64
        for rho in RHOS:
            count = sum(r['safe_quality_success'][rho] for r in subset)
            assert cell['success'][rho]['count'] == count
            assert 0 <= cell['success'][rho][CP_KEY][0] <= count/64 <= cell['success'][rho][CP_KEY][1] <= 1
        assert F(cell['mean_relative_hypervolume_exact']) == sum(F(r['relative_hypervolume_exact']) for r in subset)/64
    for pair in result['paired_method_comparisons']:
        w, n, rho = pair['world_index'], pair['budget'], pair['rho']
        outcomes = [(indexed[w, r, n, METHODS[0]]['safe_quality_success'][rho],
                     indexed[w, r, n, METHODS[1]]['safe_quality_success'][rho]) for r in range(64)]
        assert pair['both_success'] == outcomes.count((True, True))
        assert pair['both_failure'] == outcomes.count((False, False))
        assert pair['greedy_only_success'] == outcomes.count((False, True))
        assert pair['existing_only_success'] == outcomes.count((True, False))
        if rho != '9/10':
            assert not any('p_two_sided' in key or 'holm' in key for key in pair)
    for pair in result['paired_budget_comparisons']:
        w, method, low, high, rho = [pair[k] for k in ('world_index', 'method', 'low_budget', 'high_budget', 'rho')]
        diff = [int(indexed[w, r, high, method]['safe_quality_success'][rho])
                - int(indexed[w, r, low, method]['safe_quality_success'][rho]) for r in range(64)]
        assert (pair['improved'], pair['worsened'], pair['same']) == (diff.count(1), diff.count(-1), diff.count(0))
    ps = [F(t['p_two_sided_exact']) for t in result['primary_rho_09_tests']]
    for i, test in enumerate(result['primary_rho_09_tests']):
        order = sorted(range(9), key=lambda j: (ps[j], j)); position = order.index(i)
        expected = min(F(1), max((9-k) * ps[order[k]] for k in range(position+1)))
        assert F(test['holm_adjusted_p_exact']) == expected


def test_primary_test_reports_significant_deterioration_without_relabeling_it_improvement():
    rows = synthetic_panel()
    for r in rows:
        ratio = F(1) if r['method'] == METHODS[0] else F(1, 10)
        h0 = F(r['world_index']+2, 5)
        r.update(unsafe=False, empty=False, empty_parameter_intersection=False, numerical_abstention=False,
                 accepted_count=3, relative_hypervolume_exact=str(ratio), feasible_hypervolume_exact=str(h0*ratio),
                 feasible_hypervolume_loss_exact=str(h0*(1-ratio)),
                 safe_quality_success={rho: ratio >= F(rho) for rho in RHOS})
    result = summarize_results(rows)
    assert all(t['reject_familywise_05'] and t['greedy_deterioration_significant']
               and not t['greedy_improvement_significant'] for t in result['primary_rho_09_tests'])


@pytest.mark.parametrize('change', ['missing', 'duplicate', 'unprescribed_replication', 'success_on_unsafe',
                                  'missing_secondary', 'reference_changed', 'negative_time'])
def test_incomplete_or_inconsistent_panels_are_rejected(change):
    rows = synthetic_panel()
    if change == 'missing': rows.pop()
    elif change == 'duplicate': rows[-1] = deepcopy(rows[0])
    elif change == 'unprescribed_replication': rows[0]['replication'] = 64
    elif change == 'success_on_unsafe':
        r = next(r for r in rows if r['unsafe']); r['safe_quality_success']['1/2'] = True
    elif change == 'missing_secondary': del rows[0]['safe_quality_success']['1']
    elif change == 'reference_changed':
        rows[0]['feasible_hypervolume_loss_exact'] = '99'
    elif change == 'negative_time': rows[0]['inference_seconds'] = -1
    with pytest.raises(ValueError):
        summarize_results(rows)


def test_exact_tests_reject_float_pvalues_and_invalid_counts():
    with pytest.raises(TypeError):
        holm_adjust([.01])
    for pair in ((-1, 0), (True, 0), (1.0, 2)):
        with pytest.raises(ValueError):
            exact_conditional_pvalue(*pair)
