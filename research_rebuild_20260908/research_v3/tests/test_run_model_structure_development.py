from fractions import Fraction as F
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import time

import pytest

from research_v3 import run_model_structure_development as runner


@pytest.fixture
def tmp_path():
    path = Path(__file__).resolve().parents[2] / 'audit/model_structure_runner_tests' / str(time.time_ns())
    path.mkdir(parents=True)
    return path


def public():
    return SimpleNamespace(features=((F(1), F(1, 2), F(0), F(0), F(0), F(0)),) * 3125,
                           scales=(F(2, 5),) * 3125, public_identity='model')


def test_sampler_uses_declared_mean_scale_and_consumes_failed_attempt():
    source = iter([2.0, float('nan')])
    sampler = runner.ModelSampler(public(), ['-1/2', '1/5', '0', '0', '0', '0'], 8, 31,
                                  normal_source=lambda: next(source))
    assert sampler.seed_entropy == (20260921, 2400921, 8, 31)
    sample = sampler.draw(0)
    assert float.fromhex(sample['standard_normal_hex']) == 2
    assert float.fromhex(sample['response_hex']) == float(-F(2, 5)) + float(F(2, 5)) * 2
    with pytest.raises(ValueError, match='ascending'):
        sampler.draw(0)
    assert sampler.attempted == sampler.completed == 1
    with pytest.raises(ValueError, match='nonfinite'):
        sampler.draw(1)
    assert sampler.attempted == 2 and sampler.completed == 1 and sampler.failed_key == 1
    with pytest.raises(RuntimeError, match='cannot be retried'):
        sampler.draw(1)
    assert sampler.attempted == 2


def test_context_connects_the_selected_scale_calibration_and_mean_definition(monkeypatch):
    definitions = {'models': [{'id': f'g{g}_s{s}', 'gradient_id': f'g{g}', 'scale_id': f's{s}'}
                              for g in range(3) for s in range(3)],
                   'gradients': [{'id': f'g{g}', 'coefficients_exact': [str(g)] * 6} for g in range(3)],
                   'true_variance_multiplier_exact': '1'}
    problem = public()
    prepared = {'prepared_identity': 'prepared_s2'}
    design = SimpleNamespace(sampling_keys=tuple(range(3125)))
    calls = []

    def read(path):
        calls.append(path)
        if path.name == 'model_definitions.json':
            return definitions
        if path.parent.name == 'public':
            assert path.name == 's2.json.gz'
            return {'record': 's2'}
        if path.parent.name == 'prepared':
            assert path.name == 's2.json.gz'
            return prepared
        assert path.name == 'calibration.json'
        return {'3125': {'c_upper': '15'}}

    def load_calibration(p, record, scale_id):
        assert p is problem and record is prepared and scale_id == 's2'
        return {'critical': F(7, 2), 'h_exact': ['1'] * 3125,
                'calibration_metadata': {'scale_id': scale_id}}

    monkeypatch.setitem(sys.modules, 'research_v3.run_model_structure_calibration',
                        SimpleNamespace(load_calibration=load_calibration))
    monkeypatch.setattr(runner, 'read', read)
    monkeypatch.setattr(runner, 'public_model', lambda record: problem)
    monkeypatch.setattr(runner, 'load_prepared_design', lambda p, record: design)
    monkeypatch.setattr(runner, 'prepare_margins', lambda p, h, c: (p, h, c))
    ctx = runner.load_context(5)
    assert ctx['model']['id'] == 'g1_s2' and ctx['coefficients'] == ['1'] * 6
    assert ctx['margins'][2] == F(7, 2) and ctx['lr_calibration']['c_upper'] == '15'
    assert all(path.name != 'truths.json' for path in calls)


def fake_connections(monkeypatch, directory, *, fail_at=None):
    state = {'observed': [], 'snapshots': [], 'truth_reads': 0, 'samplers': 0}
    snapshot = {'test_snapshot': True}

    class Sampler:
        normal_source_kind = 'numpy_generator_standard_normal'
        seed_entropy = (20260921, 2400921, 0, 0)
        attempted = completed = 0
        failed_key = None

        def __init__(self, *args):
            state['samplers'] += 1

        def draw(self, key):
            self.attempted += 1
            if key == fail_at:
                self.failed_key = key
                raise ArithmeticError('test scalar failure')
            self.completed += 1
            return {'standard_normal_hex': (0.0).hex(), 'response_hex': (0.25).hex()}

    class Statistics:
        def __init__(self, problem):
            pass

        def observe(self, key, response):
            assert key == len(state['observed']) and response == 0.25
            state['observed'].append(key)

        def snapshot(self, design):
            assert len(state['observed']) == 3125
            return snapshot

    def directional(problem, current, margins):
        state['snapshots'].append(current)
        return {'recommended_keys': [0]}

    def lr(problem, current, design, calibration, **kwargs):
        state['snapshots'].append(current)
        return {'recommended_keys': [1], 'nonconverged_design_count': 0, 'missing_finite_lower_count': 0}

    def read_truth(path):
        assert path.name == 'truths.json'
        assert all((directory / (method + '.json.gz')).is_file() for method in runner.METHODS)
        state['truth_reads'] += 1
        return {'worlds': [{'model_id': 'g2_s2'}, {'model_id': 'g0_s0'}]}

    def evaluate(problem, recommendation, truth):
        assert truth['model_id'] == 'g0_s0'
        return {'selected': recommendation['recommended_keys']}

    monkeypatch.setattr(runner, 'ModelSampler', Sampler)
    monkeypatch.setattr(runner, 'RegressionStatistics', Statistics)
    monkeypatch.setattr(runner, 'snapshot_record', lambda current: current)
    monkeypatch.setattr(runner, 'recommend_directional', directional)
    monkeypatch.setattr(runner, 'recommend_lr', lr)
    monkeypatch.setattr(runner, 'read', read_truth)
    monkeypatch.setattr(runner, 'evaluate', evaluate)
    ctx = {'public': public(), 'model': {'id': 'g0_s0'}, 'coefficients': ['0'] * 6,
           'design': object(), 'margins': object(), 'lr_calibration': {}, 'prepared_identity': 'prepared'}
    return state, snapshot, ctx


def test_pair_shares_one_snapshot_and_saves_both_decisions_before_truth(tmp_path, monkeypatch):
    directory = tmp_path / 'pair'
    state, snapshot, ctx = fake_connections(monkeypatch, directory)
    row, cost = runner.run_pair(directory, 0, 0, ctx)
    assert state['snapshots'] == [snapshot, snapshot] and all(x is snapshot for x in state['snapshots'])
    assert state['truth_reads'] == 1 and len(state['observed']) == 3125
    assert row['model_id'] == 'g0_s0' and row['status'] == 'completed'
    assert cost['reserved_simulation_evaluations'] == cost['simulator_calls_attempted'] == 3125
    assert cost['new_simulation_evaluations'] == cost['new_statistics_updates'] == 3125
    assert cost['new_recommendations'] == 2
    with gzip.open(directory / 'responses.jsonl.gz', 'rt') as stream:
        assert len(stream.readlines()) == 3125


def test_pair_failure_keeps_actual_work_and_prevents_replay(tmp_path, monkeypatch):
    directory = tmp_path / 'pair'
    state, _, ctx = fake_connections(monkeypatch, directory, fail_at=1)
    with pytest.raises(ArithmeticError, match='test scalar failure'):
        runner.run_pair(directory, 0, 0, ctx)
    failure = json.loads((directory / 'failure.json').read_text())
    assert failure['reserved_simulation_evaluations'] == 3125
    assert failure['simulator_calls_attempted'] == 2
    assert failure['new_simulation_evaluations'] == failure['new_statistics_updates'] == 1
    assert failure['failed_key'] == 1 and failure['saved_recommendations'] == 0
    assert not state['snapshots'] and state['truth_reads'] == 0
    with pytest.raises(FileExistsError):
        runner.run_pair(directory, 0, 0, ctx)
    assert state['samplers'] == 1
