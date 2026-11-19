from fractions import Fraction as F
from types import SimpleNamespace

import pytest

from research_v3.full_domain_budget_performance import RHOS
from research_v3.run_directional_tolerance_performance import (
    METHOD, summarize, validate_calibration,
)


def outcome(ratio, *, unsafe=False, empty=False):
    ratio = F(ratio)
    return {'unsafe': unsafe, 'empty': empty, 'relative_hypervolume_exact': str(ratio),
            'accepted_count': 0 if empty else 3,
            'safe_quality_success': {rho: not unsafe and not empty and ratio >= F(rho) for rho in RHOS}}


def panel():
    return [{'world_index': w, 'replication': r,
             METHOD: outcome(('1', '1/2', '9/10', '0')[r % 4], unsafe=r % 4 == 2, empty=r % 4 == 3),
             'joint_likelihood': outcome('4/5'), 'hemisphere': outcome('1/2')}
            for w in range(3) for r in range(64)]


def test_summary_preserves_unsafe_empty_and_both_paired_directions():
    result = summarize(list(reversed(panel())))
    for cell in result['cells']:
        assert cell[METHOD]['unsafe_count'] == cell[METHOD]['empty_count'] == 16
        assert cell[METHOD]['safe_quality_success_counts'] == {'1/2': 32, '4/5': 16, '9/10': 16, '1': 16}
        assert F(cell[METHOD]['mean_relative_hypervolume_exact']) == F(3, 5)
        joint = cell['paired_hypervolume']['joint_likelihood']
        half = cell['paired_hypervolume']['hemisphere']
        assert (joint['improved'], joint['worsened'], joint['unchanged']) == (32, 32, 0)
        assert (half['improved'], half['worsened'], half['unchanged']) == (32, 16, 16)
        assert joint['worsened_replications'] == list(range(1, 64, 2))
    assert len(result['paired_success_comparisons']) == 24
    primary = [x for x in result['paired_success_comparisons'] if 'holm_development_reference' in x]
    assert len(primary) == 3
    for row in primary:
        assert row['baseline'] == 'joint_likelihood' and row['rho'] == '9/10'
        assert row['directional_tolerance_only'] == 16 and row['baseline_only'] == 0
        assert F(row['mcnemar_p_exact']) == F(1, 32768)


def test_incomplete_or_duplicate_panel_is_not_reported_complete():
    rows = panel()
    with pytest.raises(ValueError, match='192 distinct'):
        summarize(rows[:-1])
    rows[-1] = rows[0]
    with pytest.raises(ValueError, match='192 distinct'):
        summarize(rows)


def test_tolerance_calibration_requires_adjusted_content_and_matching_design():
    calibration = {'status': 'completed', 'samples': 131072, 'order_statistic': 125316,
                   'calibration_error_exact': '1/1000', 'conditional_content_exact': '950/999',
                   'marginal_coverage_lower_exact': '19/20',
                   'geometry_source': 'outputs/radial_quantile_calibration/geometry.json',
                   'critical_upper_exact': '7/2', 'public_identity': 'model', 'prepared_identity': 'design'}
    public = SimpleNamespace(public_identity='model')
    geometry = {'public_identity': 'model', 'prepared_identity': 'design', 'degrees': 3119}
    assert validate_calibration(calibration, public, geometry) == F(7, 2)
    for key, value in (('conditional_content_exact', '19/20'), ('order_statistic', 125315),
                       ('samples', 131073), ('prepared_identity', 'other')):
        with pytest.raises(ValueError):
            validate_calibration(calibration | {key: value}, public, geometry)
