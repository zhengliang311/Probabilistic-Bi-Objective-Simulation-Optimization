from fractions import Fraction as F

import pytest

from research_v3.directional_confirmation_sampling import ConfirmationSampler, ROOT_ENTROPY


def sampler(world=1, replication=0, source=lambda: 1.25):
    phi = (1, F(1, 2), F(1, 4), F(3, 4), 1, F(1, 4))
    return ConfirmationSampler([phi]*3125, [F(2, 5)]*3125, world, replication, source)


@pytest.mark.parametrize('world,mean', [(0, F(-18, 25)), (1, F(-57, 100)), (2, F(-47, 100))])
def test_exact_mean_and_machine_response_formula(world, mean):
    sample = sampler(world)
    row = sample.draw(0)
    assert row == {'key': 0, 'standard_normal_hex': (1.25).hex(),
                   'response_hex': (float(mean)+float(F(2, 5))*1.25).hex()}
    assert sample.attempted == sample.completed == 1
    assert not sample.failed and sample.failed_key is None
    assert sample.normal_source_kind == 'injected_test_source'


def test_ascending_once_only_and_complete_counts():
    sample = sampler(source=lambda: 0.0)
    with pytest.raises(ValueError):
        sample.draw(1)
    assert sample.attempted == sample.completed == 0
    sample.draw(0)
    with pytest.raises(ValueError):
        sample.draw(0)
    for key in range(1, 3125):
        sample.draw(key)
    with pytest.raises(StopIteration):
        sample.draw(3125)
    assert sample.attempted == sample.completed == 3125


@pytest.mark.parametrize('failure', ['exception', 'nonfinite'])
def test_failed_scalar_attempt_disables_retry(failure):
    calls = []
    def source():
        calls.append(1)
        if failure == 'exception':
            raise ArithmeticError('Injected scalar failure')
        return float('nan')
    sample = sampler(source=source)
    with pytest.raises((ArithmeticError, ValueError)):
        sample.draw(0)
    assert sample.attempted == 1 and sample.completed == 0
    assert sample.failed and sample.failed_key == 0
    with pytest.raises(RuntimeError):
        sample.draw(0)
    assert len(calls) == 1 and sample.attempted == 1


def test_entropy_distinguishes_world_and_unbounded_replication_without_draws():
    samples = [sampler(0, 0), sampler(1, 0), sampler(1, 64), sampler(1, 1000)]
    assert [s.seed_entropy for s in samples] == [ROOT_ENTROPY+pair for pair in ((0, 0), (1, 0), (1, 64), (1, 1000))]
    assert all(s.attempted == s.completed == 0 for s in samples)
