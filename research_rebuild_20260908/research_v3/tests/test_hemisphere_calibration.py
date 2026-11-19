from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.hemisphere_calibration import HemisphereCDFEngine
from research_v3.radial_quantile_numeric import RadialCDFPartition


def engine():
    return HemisphereCDFEngine(started=0.0, clock=lambda: 0.0)


def number(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


@pytest.mark.parametrize('h', [0, F(1, 4), 1, 3, 8])
def test_chi5_formula_and_mixture_enclose_independent_gamma(h):
    computation = engine()
    five, mixture = computation.chi5_survival(h), computation.radial_survival(h)
    with mp.workdps(100):
        q = number(h)**2/2
        expected5 = mp.gammainc(mp.mpf('2.5'), q, mp.inf, regularized=True)
        expected6 = mp.gammainc(3, q, mp.inf, regularized=True)
        assert number(five.lo) <= expected5 <= number(five.hi)
        assert number(mixture.lo) <= (expected5+expected6)/2 <= number(mixture.hi)
    six = computation._chi6_sf_point(F(h)**2)
    assert h == 0 or mixture.hi < six.lo
    assert computation.counts()['point_attempts'] == 0


def test_monotone_mass_cache_and_component_records():
    computation = engine()
    masses = [computation.radial_mass_record(a, b) for a, b in ((0, 1), (1, 2), (0, 2))]
    assert all(interval.lo > 0 for interval, _ in masses)
    assert F(masses[0][0].lo) + F(masses[1][0].lo) <= F(masses[2][0].hi)
    assert len(computation.chi5_records) == len(computation.hemisphere_records) == 3
    assert computation.counts()['hemisphere_cache_hits'] == 3
    assert masses[-1][1]['hemisphere_point_ids'] == [0, 2]
    assert all('chi5_sf_interval' in r and 'chi6_sf_interval' in r
               for r in masses[-1][1]['endpoint_components'])


def test_partition_root_uses_mixture_and_counts_actual_df3119_points():
    computation = engine()
    geometry = dict(rank=6, degrees=3119, sample_count=3125,
                    k_min_squared_exact='1', k_max_squared_exact='4',
                    k_min_interval=['1', '1'], k_max_interval=['2', '2'])
    partition = RadialCDFPartition(geometry, 3, engine=computation)
    before = partition.summary()['probability_bounds'][0]
    partition.step()
    after = partition.summary()['probability_bounds'][0]
    assert F(before[0]) <= F(after[0]) <= F(after[1]) <= F(before[1])
    assert partition.summary()['leaf_count'] == 2
    assert computation.counts()['node_completed'] == 3
    assert computation.counts()['point_attempts'] == computation.counts()['point_completed']
    assert computation.counts()['recurrence_terms_completed'] == 1559*computation.counts()['point_completed']
    assert partition.state()['nodes'][0]['radial_mass_record']['distribution'] == 'half_chi5_plus_half_chi6'


def test_invalid_mass_and_radius_rejected_before_work():
    computation = engine()
    with pytest.raises(ValueError):
        computation.radial_survival(-1)
    with pytest.raises(ValueError):
        computation.radial_mass_record(2, 1)
    assert computation.counts()['hemisphere_formula_attempts'] == 0
