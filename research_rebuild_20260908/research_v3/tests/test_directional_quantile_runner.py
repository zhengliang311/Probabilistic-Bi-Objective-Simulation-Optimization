"""Resource enforcement tests use a synthetic partition, never a formal run."""
from fractions import Fraction as F
import pytest

from research_v3.run_directional_quantile_numeric import refine_shared, stopping_reason


def summary(width='1/2', tail='1/1000000000', leaves=1):
    return {'inside_probability_bounds': [['0', width]] * 5,
            'tail_mass_upper_exact': tail, 'leaf_count': leaves,
            'maximum_inside_width_exact': width}


def test_precision_requires_all_five_and_tail():
    row = summary('1/10000')
    assert stopping_reason(row, 0) == 'precision_target_met'
    row['inside_probability_bounds'][4] = ['0', '1/9999']
    assert stopping_reason(row, 0) is None
    assert stopping_reason(summary('0', '1/999999'), 0) is None


def test_precision_precedes_resource_stop_and_leaf_precedes_time():
    assert stopping_reason(summary('0', leaves=65536), 120) == 'precision_target_met'
    assert stopping_reason(summary(leaves=65536), 120) == 'leaf_budget_exhausted'
    assert stopping_reason(summary(), 120) == 'time_budget_exhausted'


@pytest.mark.parametrize('bounds', [[], [['1','0']] * 5, [['0','2']] * 5, [['-1','0']] * 5])
def test_invalid_probability_bounds_rejected(bounds):
    row = summary()
    row['inside_probability_bounds'] = bounds
    with pytest.raises(ValueError):
        stopping_reason(row, 0)


class FakePartition:
    def __init__(self, times):
        self.times = times
        self.steps = 0
    def summary(self):
        return summary(leaves=self.steps + 1)
    def step(self):
        self.steps += 1
        self.times[0] += 10
        return {'parent_id': self.steps - 1}


def test_no_split_started_when_preparation_consumes_entire_budget():
    times = [120.0]
    p = FakePartition(times)
    result = refine_shared(p, 0, clock=lambda: times[0])
    assert p.steps == 0 and result['stop_reason'] == 'time_budget_exhausted'


def test_one_atomic_overrun_retains_final_complete_partition():
    times = [119.0]
    p = FakePartition(times)
    result = refine_shared(p, 0, clock=lambda: times[0])
    assert p.steps == 1 and result['final_summary']['leaf_count'] == 2
    assert result['deadline_overrun_seconds'] == 9
    assert result['splits_started_before_deadline_and_finished_after'] == 1
    assert result['timed_split_trace'][0]['before_seconds'] == 119


def test_five_requests_do_not_get_five_separate_leaf_allowances():
    times = [0.0]
    p = FakePartition(times)
    result = refine_shared(p, 0, clock=lambda: times[0], leaves=3)
    assert p.steps == 2 and result['stop_reason'] == 'leaf_budget_exhausted'
    assert len(result['final_summary']['inside_probability_bounds']) == 5


def test_deadline_rechecked_immediately_before_starting_split():
    times = iter([119.9, 120.1, 120.2])
    p = FakePartition([0.0])
    result = refine_shared(p, 0, clock=lambda: next(times))
    assert p.steps == 0 and result['stop_reason'] == 'time_budget_exhausted'
