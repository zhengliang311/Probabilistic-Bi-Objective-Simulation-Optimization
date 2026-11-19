from fractions import Fraction as F
import json

import numpy as np
import pytest

from research_v3 import run_predictive_validation_selection_batch as batch


def prepare(monkeypatch, tmp_path):
    monkeypatch.setattr(batch, 'ROOT', tmp_path)
    monkeypatch.setattr(batch, 'OUTPUT', tmp_path / 'output')
    monkeypatch.setattr(batch, 'SOURCE', tmp_path / 'S')
    monkeypatch.setattr(batch, 'DIAGNOSTIC', tmp_path / 'diagnostic')
    batch.OUTPUT.mkdir()


def write(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding='utf8')


def test_protocol_rejects_unfixed_seed_before_any_portfolio(monkeypatch, tmp_path):
    prepare(monkeypatch, tmp_path)
    protocol = dict(batch.REQUIRED_PROTOCOL)
    protocol['remaining_selection_seed_rule'] = 'changed after evaluation'
    write(batch.OUTPUT / 'protocol.json', protocol)
    with pytest.raises(ValueError, match='remaining_selection_seed_rule'):
        batch.run()
    assert not (batch.OUTPUT / 'models').exists()
    protocol['remaining_selection_seed_rule'] = batch.REQUIRED_PROTOCOL['remaining_selection_seed_rule']
    write(batch.OUTPUT / 'protocol.json', protocol)
    assert batch.validate_protocol() == protocol


def test_rep00_reuses_portfolio_without_context_or_any_draw(monkeypatch, tmp_path):
    prepare(monkeypatch, tmp_path)
    original = {'model_id': 'g0_s0', 'model_index': 0, 'replication': 0,
                'selected_keys': [2, 5], 'old_selected_keys': [1, 3],
                'selection_seed_entropy': [20260923, 30, 0, 0], 'selection_draws': 2048,
                'sample_objective_hypervolume_exact': '19/27',
                'greedy_step_gains_exact': ['1/2', '11/54'],
                'source_selection_path': 'S/g0_s0/rep00/selection.json'}
    write(batch.DIAGNOSTIC / 'g0_s0/selection.json', original)
    def forbidden(*args, **kwargs):
        raise AssertionError('Rep00 must not regenerate its existing selection')
    monkeypatch.setattr(batch, 'context', forbidden)
    monkeypatch.setattr(batch, 'draw_validation_predictive', forbidden)
    result = batch.run_pair(0, 0)
    assert all(result[k] == v for k, v in original.items())
    assert result['counts']['reused_predictive_selections'] == 1
    assert result['counts']['new_selection_predictive_draws'] == 0
    assert result['counts']['saved_selection_snapshots_read'] == 0


def test_new_replication_reads_only_S_and_uses_fixed_seed(monkeypatch, tmp_path):
    prepare(monkeypatch, tmp_path)
    source = batch.SOURCE / 'g0_s0/rep07/selection.json'
    write(source, {'model_id': 'g0_s0', 'model_index': 0, 'replication': 7, 'degrees': 776,
                   'selected_keys': [0], 'statistics': {'coefficient_estimate_intervals': [['0', '2']]*6,
                                                       'sse_interval': ['700', '702']}})
    read_paths, original_read = [], batch.read
    def only_S(path):
        read_paths.append(path)
        assert path == source
        return original_read(path)
    monkeypatch.setattr(batch, 'read', only_S)
    public = {'features': np.zeros((3, 6)), 'offsets': np.zeros(3), 'margins': np.ones(3),
              'objectives': [(F(0), F(0))]*3, 'cov_sum': np.eye(6)}
    monkeypatch.setattr(batch, 'context', lambda scale: public)
    def draw(beta, sse, cov, size, entropy):
        np.testing.assert_array_equal(beta, np.ones(6))
        assert sse == 701 and size == 2048 and entropy == [20260923, 30, 0, 0, 7]
        return np.zeros((size, 6)), np.ones(size)
    monkeypatch.setattr(batch, 'draw_validation_predictive', draw)
    monkeypatch.setattr(batch, 'greedy_expected_hv', lambda objectives, accepted, capacity:
                        ((1, 2), F(19, 27), (F(1, 2), F(11, 54))))
    result = batch.run_pair(0, 7)
    assert read_paths == [source]
    assert result['selected_keys'] == [1, 2]
    assert result['sample_objective_hypervolume_exact'] == '19/27'
    assert result['counts']['new_selection_predictive_draws'] == 2048
    assert result['counts']['new_selection_risk_calculations'] == 2048*3
    assert result['counts']['actual_validation_statistics_read'] == 0
    assert result['counts']['raw_response_records_read'] == 0
