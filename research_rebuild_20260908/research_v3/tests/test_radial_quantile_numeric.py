"""Fixed scalar mathematics and synthetic resources, never a calibration run."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.certified_numeric import Interval
from research_v3 import radial_quantile_numeric as radial


class Clock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


def engine(**kwargs):
    return radial.RadialCDFEngine(started=0.0, clock=Clock(), **kwargs)


def number(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def enclosed(interval, expected):
    assert number(interval.lo) <= expected <= number(interval.hi)


def geometry():
    # Synthetic extrema, deliberately wide but valid root enclosures.
    return dict(rank=6, degrees=3119, sample_count=3125,
                k_min_squared_exact='9/4', k_max_squared_exact='25/4',
                k_min_interval=['1', '2'], k_max_interval=['2', '3'])


@pytest.mark.parametrize('q', [F(3000), F(3119), F(3300)])
def test_fixed_points_contain_independent_half_integer_gamma(q):
    computation = engine()
    actual = computation.cdf_point(q)
    with mp.workdps(110):
        expected = mp.gammainc(mp.mpf(3119)/2, 0, number(q)/2, regularized=True)
        enclosed(actual, expected)
    assert F(actual.hi)-F(actual.lo) < F(1, 10**40)
    point = computation.state()['point_records'][0]
    assert point['recurrence_terms_completed'] == 1559
    assert point['recurrence_updates_completed'] == 1558
    assert point['normal_base_interval'] and point['initial_term_interval']
    assert point['correction_interval'] and point['raw_cdf_interval']
    assert point['status'] == 'completed'


def test_exact_cache_scalar_and_interval_work_counts():
    computation = engine(point_limit=2)
    a = computation.cdf_point(3000)
    assert computation.cdf_point('3000.0') == a
    b = computation.cdf_interval(Interval(Decimal(3000), Decimal(3300)))
    sf, evidence = computation.sf_record(Interval(Decimal(3000), Decimal(3300)))
    assert b.lo == a.lo
    assert evidence['point_ids'] == [0, 1]
    assert sf == radial._probability(1-b)
    counts = computation.counts()
    assert counts['point_attempts'] == counts['point_completed'] == 2
    assert counts['recurrence_terms_completed'] == 3118
    assert counts['cache_hits'] == 4
    with pytest.raises(radial.BudgetExceeded) as caught:
        computation.cdf_point(3200)
    assert caught.value.reason == 'point_budget_exhausted'
    assert caught.value.partial_record['requested_q_exact'] == '3200'
    assert computation.counts()['point_attempts'] == 2
    # Exhausting the scalar quota does not invalidate already cached values.
    assert computation.cdf_point(3000) == a


def test_interval_partial_exhaustion_keeps_paid_first_endpoint():
    computation = engine(point_limit=1)
    with pytest.raises(radial.BudgetExceeded):
        computation.sf_interval(Interval(Decimal(3000), Decimal(3300)))
    assert computation.counts()['point_attempts'] == 1
    assert computation.point_records[0]['status'] == 'completed'
    assert computation.state()['cdf_cache_entries'][0]['q_exact'] == '3000'


def test_zero_and_invalid_inputs_do_not_get_silently_reinterpreted():
    computation = engine()
    assert computation.cdf_point(0) == Interval.point(0)
    assert computation.point_records[0]['recurrence_terms_completed'] == 0
    assert computation.point_records[0]['zero_argument_identity']
    for invalid in (-1, True, 1.0):
        with pytest.raises((TypeError, ValueError)):
            computation.cdf_point(invalid)
    assert computation.counts()['point_attempts'] == 1
    with pytest.raises(ValueError):
        computation.radial_mass(2, 1)
    with pytest.raises(ValueError):
        computation.radial_survival(-1)


def test_chi6_closed_mass_and_narrow_tail_cancellation():
    computation = engine(point_limit=0)
    with mp.workdps(110):
        enclosed(computation.radial_survival(8), 545*mp.exp(-32))
        for left, right in [(F(0), F(3)), (F(7), F(7)+F(1, 10**30))]:
            actual, evidence = computation.radial_mass_record(left, right)
            sf = lambda h: mp.exp(-h*h/2)*(1+h*h/2+h**4/8)
            enclosed(actual, sf(number(left))-sf(number(right)))
            assert actual.lo >= 0
            assert evidence['left_survival_interval'] and evidence['chi6_point_ids']
        cdf = computation.chi_square6_cdf(Interval(Decimal(1), Decimal(2)))
        enclosed(cdf, mp.gammainc(3, 0, mp.mpf('0.75'), regularized=True))
    assert computation.counts()['point_attempts'] == 0


@pytest.mark.parametrize('h,c,branch,expected', [
    (F(1), F(3), 'k_max', (F(3,5), F(2,3))),
    (F(5), F(3), 'k_min', (F(7,5), F(3,2))),
    (F(3), F(3), 'h_equals_c_identity', (F(1), F(1))),
    (F(0), F(0), 'h_equals_c_identity', (F(1), F(1)))])
def test_exact_ratio_dependency_and_branch_reversal(h, c, branch, expected):
    actual, record = radial.rbar_record(h, c, geometry())
    assert record['branch'] == branch
    assert F(actual.lo) <= expected[0] <= expected[1] <= F(actual.hi)
    assert F(actual.hi)-F(actual.lo) <= expected[1]-expected[0]+F(1, 10**70)


def test_ratio_interval_crosses_switch_and_rejects_false_root_metadata():
    value = radial.rbar_interval(Interval(Decimal(1), Decimal(5)), 3, geometry())
    assert F(value.lo) <= F(3,5) and F(value.hi) >= F(3,2)
    wrong = geometry()
    wrong['k_min_squared_exact'] = '100'
    with pytest.raises(ValueError):
        radial.rbar_record(1, 3, wrong)


def test_atomic_scalar_may_finish_after_deadline_but_no_next_request(monkeypatch):
    computation = engine(seconds=1.0)
    original = radial.normal_cdf_interval

    def consume_time(value):
        result = original(value)
        computation.clock.value = 2.0
        return result

    monkeypatch.setattr(radial, 'normal_cdf_interval', consume_time)
    computation.cdf_point(3119)
    assert computation.point_records[0]['finished_after_deadline']
    assert computation.point_records[0]['recurrence_terms_completed'] == 1559
    with pytest.raises(radial.BudgetExceeded) as caught:
        computation.cdf_point(3119)
    assert caught.value.reason == 'time_budget_exhausted'
    assert computation.counts()['point_attempts'] == 1


def test_failed_recurrence_keeps_actual_partial_progress(monkeypatch):
    # A deliberate arithmetic fault, not a valid numerical approximation.
    radial.pi_interval()
    monkeypatch.setattr(radial, 'normal_cdf_interval', lambda _: Interval.point(1))
    original = Interval.__add__
    calls = [0]

    def fail_on_fifth_add(self, other):
        calls[0] += 1
        if calls[0] == 5:
            raise ArithmeticError('synthetic accumulation failure')
        return original(self, other)

    monkeypatch.setattr(Interval, '__add__', fail_on_fifth_add)
    computation = engine()
    with pytest.raises(ArithmeticError) as caught:
        computation.cdf_point(3119)
    point = computation.point_records[0]
    assert point['status'] == 'failed'
    assert point['recurrence_terms_completed'] == 3
    assert point['recurrence_updates_completed'] == 3
    assert point['partial_correction_interval'] and point['partial_term_interval']
    assert caught.value.partial_record['phase'] == 'scalar_chi_square_recurrence'
    assert computation.counts()['point_failed'] == 1
    assert not computation.state()['cdf_cache_entries']


class ToyEngine(radial.RadialCDFEngine):
    """Only tree/resource fixtures: a monotone toy survival, no chi-square call."""
    def __init__(self):
        super().__init__(started=0.0, clock=Clock())
        self.sf_calls = 0
        self.fail_sf_call = None

    def sf_record(self, value):
        self.sf_calls += 1
        if self.sf_calls == self.fail_sf_call:
            raise radial.BudgetExceeded('synthetic_point_limit', {'paid_sf_calls':self.sf_calls})
        result = 1/(1+value)
        return result, {'toy_survival_interval':radial._record(result)}


def tree_only(partition):
    state = partition.state()
    return {key:state[key] for key in ('nodes','leaf_ids','split_trace','special_split_pending',
                                      'inside_probability_bounds','probability_bounds')}


def test_shared_tree_forces_c_split_then_keeps_coverage_and_nested_bounds():
    computation = ToyEngine()
    partition = radial.RadialCDFPartition(geometry(), 3, engine=computation)
    initial = tuple(map(F, partition.summary()['inside_probability_bounds'][0]))
    split = partition.step()
    assert split['split_kind'] == 'critical_branch_split'
    assert split['split_at_exact'] == '3'
    for _ in range(3):
        assert partition.step()['split_kind'] == 'interval_midpoint'
    state = partition.state()
    assert state['leaf_count'] == 5 and state['step_count'] == 4
    leaves = sorted((F(state['nodes'][i]['left_exact']), F(state['nodes'][i]['right_exact']))
                    for i in state['leaf_ids'])
    assert leaves[0][0] == 0 and leaves[-1][1] == 8
    assert all(a[1] == b[0] for a,b in zip(leaves, leaves[1:]))
    final = tuple(map(F, state['inside_probability_bounds'][0]))
    assert initial[0] <= final[0] <= final[1] <= initial[1]
    for node in state['nodes']:
        intrinsic = tuple(map(F, node['intrinsic_bounds'][0]))
        effective = tuple(map(F, node['effective_bounds'][0]))
        assert intrinsic[0] <= effective[0] <= effective[1] <= intrinsic[1]
        if node['children']:
            child = [tuple(map(F, state['nodes'][i]['effective_bounds'][0])) for i in node['children']]
            assert effective == (max(intrinsic[0], sum(v[0] for v in child)),
                                 min(intrinsic[1], sum(v[1] for v in child)))
    probability = tuple(map(F, state['probability_bounds'][0]))
    assert probability == (final[0], min(F(1), final[1]+F(state['tail_mass_upper_exact'])))
    assert computation.counts()['point_attempts'] == 0


def test_second_child_failure_keeps_tree_and_complete_first_child_evidence():
    computation = ToyEngine()
    partition = radial.RadialCDFPartition(geometry(), 3, engine=computation)
    before = tree_only(partition)
    heap_before = deepcopy(partition._heap)
    computation.fail_sf_call = computation.sf_calls+3
    with pytest.raises(radial.BudgetExceeded) as caught:
        partition.step()
    assert tree_only(partition) == before
    assert partition._heap == heap_before
    partial = caught.value.partial_record
    assert len(partial['completed_uncommitted_children']) == 1
    assert partial['nested_failure']['phase'] == 'radial_node'
    assert computation.counts()['node_completed'] == 2
    assert computation.counts()['split_attempts'] == 1
    assert computation.counts()['split_completed'] == 0
    # Synthetic recovery only: demonstrate the previous tree was not corrupted.
    computation.fail_sf_call = None
    assert partition.step()['leaf_count_after'] == 2


def test_disjoint_ancestor_bound_raises_and_keeps_tree(monkeypatch):
    computation = ToyEngine()
    partition = radial.RadialCDFPartition(geometry(), 3, engine=computation)
    before = tree_only(partition)
    original = partition._build_node

    def invalid_child(*args):
        node = original(*args)
        node['effective_bounds'] = [['1','1']]
        return node

    monkeypatch.setattr(partition, '_build_node', invalid_child)
    with pytest.raises(ArithmeticError) as caught:
        partition.step()
    assert tree_only(partition) == before
    assert caught.value.partial_record['nested_failure']['candidate']
    assert len(caught.value.partial_record['completed_uncommitted_children']) == 2


@pytest.mark.parametrize('critical', [0, 8, 9])
def test_no_empty_forced_split_at_or_outside_root(critical):
    partition = radial.RadialCDFPartition(geometry(), critical, engine=ToyEngine())
    assert not partition.summary()['special_split_pending']
    assert partition.step()['split_at_exact'] == '4'
