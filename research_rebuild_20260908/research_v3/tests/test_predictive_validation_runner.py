from fractions import Fraction as F
import json

import numpy as np

from research_v3 import run_predictive_validation_diagnostic as runner


def test_paired_mean_error_uses_variance_of_differences():
    result = runner.sample_summary(np.array([-2, 0, 2]), 4)
    assert F(result['mean_exact']) == 0
    assert F(result['standard_error_squared_exact']) == F(1, 12)


def test_selection_is_saved_before_independent_evaluation_and_only_S_is_read(tmp_path, monkeypatch):
    directory = tmp_path / 'model'
    source = {'model_id': 'g0_s0', 'model_index': 0, 'replication': 0, 'degrees': 776,
              'selected_keys': [0], 'statistics': {
                  'coefficient_estimate_intervals': [['-10', '-10']] + [['0', '0']] * 5,
                  'sse_interval': ['776', '776']}}
    reads = []
    def read(path):
        reads.append(path)
        assert path.name == 'selection.json'
        return source
    monkeypatch.setattr(runner, 'read', read)
    monkeypatch.setattr(runner, 'TRAIN_DRAWS', 8)
    monkeypatch.setattr(runner, 'EVALUATION_DRAWS', 16)
    monkeypatch.setattr(runner, 'context', lambda _: {
        'features': np.array([[1, 0, 0, 0, 0, 0]] * 3),
        'offsets': np.zeros(3), 'margins': np.ones(3), 'cov_sum': np.eye(6),
        'objectives': ((F(0), F(1, 2)), (F(1, 2), F(0)), (F(3, 4), F(3, 4)))})
    stages = []
    def draw(beta, sse, covariance, size, entropy):
        stages.append(entropy)
        if entropy[-1] == 1:
            saved = json.loads((directory / 'selection.json').read_text(encoding='utf-8'))
            assert saved['selected_keys'] == [0, 1]
        else:
            assert not (directory / 'selection.json').exists()
        return np.tile(beta, (size, 1)), np.ones(size)
    monkeypatch.setattr(runner, 'draw_validation_predictive', draw)
    result = runner.run_pair(0, directory)
    assert stages == [[20260923, 30, 0, 0], [20260923, 30, 0, 1]]
    assert len(reads) == 1 and result['union_keys'] == [0, 1]
    assert result['counts']['evaluation_risk_calculations'] == 32
    assert result['counts']['raw_response_records_read'] == 0
    assert F(result['paired_hypervolume_difference']['mean_exact']) == F(1, 4)
