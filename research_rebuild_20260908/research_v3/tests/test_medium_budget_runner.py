"""Artificial fixtures only: never run the 3125-design experiment or its RNG."""
from fractions import Fraction as F
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from research_v3 import run_medium_budget as runner


@pytest.fixture
def tmp_path():
    # This Windows host denies pytest's mode-0700 temporary directories.
    # Ordinary workspace directories avoid that unrelated fixture limitation.
    # Retain each unique, tiny fixture instead of recursively deleting files.
    path = Path(__file__).resolve().parents[2]/'reviews/medium_budget_runner_unit_fixtures'/uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    (path/'UNIT_FIXTURE_ONLY.txt').write_text('Artificial runner test; no Gaussian sampling or performance result.\n', encoding='utf-8')
    return path


def fixture_problem():
    return SimpleNamespace(objectives=((F(1, 4), F(1, 2)), (F(1, 2), F(1, 4)),
                                       (F(1, 8), F(1, 8))),
                           means=(F(-1),)*3, scales=(F(1, 2),)*3)


def fixture_recommendation(selected):
    return {'recommended_keys': selected, 'accepted_keys': selected,
            'theta_estimate_interval': ['0', '0'], 'variance_estimate_interval': ['1', '1'],
            'q_bound_table': [{'scale': '1/2', 'raw_upper': '1', 'used_upper': '3/4'}]}


@pytest.mark.parametrize('selected,unsafe,empty,hv', [
    ([0, 1], False, False, F(1, 2)), ([0], False, False, F(3, 8)),
    ([0, 2], True, False, F(3, 8)),
    ([2], True, False, F(0)), ([], False, True, F(0))])
def test_evaluate_counts_only_feasible_hv_and_requires_whole_output_safe(selected, unsafe, empty, hv):
    truth = {'feasible_keys': [0, 1], 'optimum_lower_exact': '1/2', 'theta': '0', 'variance': '1'}
    prior = {'optimum_lower_exact': '1/4'}
    result = runner.evaluate(fixture_problem(), fixture_recommendation(selected), truth,
                             prior, [(0, -0.9), (1, -1.1)])
    assert result['unsafe'] is unsafe and result['empty'] is empty
    assert F(result['feasible_hypervolume_exact']) == hv
    assert F(result['relative_hypervolume_exact']) == hv/F(1, 2)
    assert F(result['feasible_hypervolume_loss_exact']) == F(1, 2)-hv
    assert F(result['prior_gain_exact']) == hv-F(1, 4)
    for rho in runner.RHOS:
        assert result['safe_quality_success'][str(rho)] is (not unsafe and not empty and hv >= rho/F(2))


def test_cp_zero_and_all_success_closed_forms():
    n = 64
    assert runner.cp(0, n)[0] == 0
    assert runner.cp(0, n)[1] == pytest.approx(1-.025**(1/n), abs=2e-15)
    assert runner.cp(n, n)[0] == pytest.approx(.025**(1/n), abs=2e-15)
    assert runner.cp(n, n)[1] == 1


def artificial_rows():
    rows = []
    sets = {(60, 0): {0}, (60, 1): {0, 1}, (240, 0): {0, 1},
            (240, 1): {0}, (960, 0): {0, 1, 2, 3}, (960, 1): {0, 1, 2, 3}}
    for w in range(3):
        for n in runner.BUDGETS:
            for m, name in enumerate(runner.METHODS):
                for seed in range(64):
                    success = seed % 4 in sets[n, m]
                    rows.append({'world_index': w, 'budget': n, 'method': name, 'seed': seed,
                                 'unsafe': False, 'empty': not success,
                                 'safe_quality_success': {str(r): success for r in runner.RHOS},
                                 'relative_hypervolume': float(success),
                                 'feasible_hypervolume_loss': float(not success),
                                 'accepted_count': int(success), 'prior_relative_hypervolume': .1,
                                 'inference_seconds': .2,
                                 'quantile_bound_excess_diagnostic': {'raw': {'mean': .3}, 'used': {'mean': .2}}})
    return rows


def test_summarize_uses_same_seed_pairing_and_complete_rho_panel():
    result = runner.summarize(artificial_rows())
    assert len(result['cells']) == 18
    assert len(result['paired_method_success']) == 36
    assert len(result['paired_budget_success']) == 48
    for row in result['paired_method_success']:
        if row['budget'] == 60:
            assert (row['band_only_success'], row['rectangle_only_success'], row['same_outcome']) == (16, 0, 48)
            assert row['paired_mean_difference'] == .25
        elif row['budget'] == 240:
            assert (row['band_only_success'], row['rectangle_only_success'], row['same_outcome']) == (0, 16, 48)
            assert row['paired_mean_difference'] == -.25
        else:
            assert row['same_outcome'] == 64 and row['paired_mean_difference'] == 0
    for row in result['paired_budget_success']:
        if row['low_budget'] == 60 and row['method'] == runner.METHODS[1]:
            assert row['worsened_count'] == 16 and row['paired_mean_difference'] == -.25
    for row in result['cells']:
        assert set(row['success']) == {str(r) for r in runner.RHOS}
        assert row['unsafe']['pointwise_one_sided_95_upper'] == pytest.approx(1-.05**(1/64), abs=2e-15)
        assert row['unsafe']['pointwise_one_sided_95_upper'] < row['unsafe']['pointwise_two_sided_95_cp'][1]


@pytest.mark.parametrize('mutation', ['missing', 'duplicate'])
def test_summarize_rejects_missing_or_duplicate_macro_replicates(mutation):
    rows = artificial_rows()
    if mutation == 'missing':
        rows.pop()
    else:
        rows[-1] = dict(rows[-2])
    with pytest.raises(ArithmeticError):
        runner.summarize(rows)


def test_save_and_prepare_never_overwrite_existing_work(tmp_path, monkeypatch):
    target = tmp_path/'result.json'
    runner.save(target, {'old': 1})
    original = target.read_bytes()
    with pytest.raises(FileExistsError):
        runner.save(target, {'new': 2})
    assert target.read_bytes() == original
    monkeypatch.setattr(runner, 'make_problem', lambda: pytest.fail('No model construction on rejected overwrite'))
    with pytest.raises(FileExistsError):
        runner.prepare(tmp_path)


def _ready(path, inputs=None, sources=None):
    runner.save(path/'ready.json', {'input_hashes': inputs or {}, 'source_hashes': sources or {},
                                   'preparation_seconds': 0})


def test_execute_rejects_changed_prepared_input_before_start(tmp_path, monkeypatch):
    target = tmp_path/'protocol.json'
    target.write_text('original', encoding='utf-8')
    _ready(tmp_path, {'protocol.json': runner.sha(target)})
    target.write_text('modified', encoding='utf-8')
    monkeypatch.setattr(runner, 'RawSampler', lambda *args: pytest.fail('No random source allowed'))
    with pytest.raises(ArithmeticError, match='Prepared input changed'):
        runner.execute(tmp_path)
    assert not (tmp_path/'started.json').exists()


@pytest.mark.parametrize('changed', ['current', 'snapshot'])
def test_execute_rejects_source_mismatch_before_start(tmp_path, monkeypatch, changed):
    current = tmp_path/'current'
    output = tmp_path/'output'
    current.mkdir()
    (output/'source_snapshot').mkdir(parents=True)
    (current/'fixture.py').write_text('fixed', encoding='utf-8')
    (output/'source_snapshot/fixture.py').write_text('fixed', encoding='utf-8')
    _ready(output, sources={'fixture.py': runner.sha(current/'fixture.py')})
    location = current/'fixture.py' if changed == 'current' else output/'source_snapshot/fixture.py'
    location.write_text('changed', encoding='utf-8')
    monkeypatch.setattr(runner, 'ROOT', current)
    monkeypatch.setattr(runner, 'RawSampler', lambda *args: pytest.fail('No random source allowed'))
    with pytest.raises(ArithmeticError, match='Prepared source changed'):
        runner.execute(output)
    assert not (output/'started.json').exists()


def test_execute_never_resumes_started_output(tmp_path, monkeypatch):
    _ready(tmp_path)
    runner.save(tmp_path/'started.json', {'old_attempt': True})
    monkeypatch.setattr(runner, 'make_problem', lambda: pytest.fail('Started output cannot resume'))
    with pytest.raises(FileExistsError):
        runner.execute(tmp_path)


def test_artificial_control_flow_shared_prefix_and_freeze_before_evaluation(tmp_path, monkeypatch):
    # These four constants are fixture values. No Gaussian RNG, real statistics,
    # real inference, or optimization performance evaluation is invoked.
    problem = SimpleNamespace()
    calls, recommended_prefixes, evaluated_prefixes = [], [], []
    class FakeSampler:
        def __init__(self, *args):
            pass
        def observe(self, key):
            calls.append(key)
            return (1.0, 2.0, 3.0, 4.0)[key]
    class FakeStats:
        def __init__(self, _problem):
            self.used = set()
        def observe(self, key, response):
            self.used.add(key)
    def fake_recommend(p, stats, calibration, method):
        assert p is problem
        recommended_prefixes.append(tuple(sorted(stats.used)))
        return {'recommended_keys': [], 'method': method, 'budget': len(stats.used)}
    def fake_evaluate(p, recommendation, truth, prior, responses):
        assert len(list((tmp_path/'recommendations').glob('*.json'))) == 6
        assert calls == [0, 1, 2, 3]
        evaluated_prefixes.append(tuple(key for key, _ in responses))
        return {'fixture_only': True}
    _ready(tmp_path)
    runner.save(tmp_path/'protocol.json', {'order': [0, 1, 2, 3], 'role': 'unit_fixture_only'})
    runner.save(tmp_path/'calibration.json', {str(n): {} for n in (2, 3, 4)})
    runner.save(tmp_path/'geometry.json', {'worlds': [{}], 'prior': {}})
    monkeypatch.setattr(runner, 'make_problem', lambda: problem)
    monkeypatch.setattr(runner, 'WORLD_PARAMETERS', ((F(0), F(1)),))
    monkeypatch.setattr(runner, 'REPLICATIONS', 1)
    monkeypatch.setattr(runner, 'BUDGETS', (2, 3, 4))
    monkeypatch.setattr(runner, 'RawSampler', FakeSampler)
    monkeypatch.setattr(runner, 'SufficientStatistics', FakeStats)
    monkeypatch.setattr(runner, 'recommend', fake_recommend)
    monkeypatch.setattr(runner, 'evaluate', fake_evaluate)
    with pytest.raises(ArithmeticError, match='Final counts differ'):
        runner.execute(tmp_path)
    expected = [(0, 1), (0, 1), (0, 1, 2), (0, 1, 2), (0, 1, 2, 3), (0, 1, 2, 3)]
    assert recommended_prefixes == expected == evaluated_prefixes
    assert calls == [0, 1, 2, 3]
    events = [json.loads(line) for line in (tmp_path/'events.jsonl').read_text().splitlines()]
    assert events[-1]['event'] == 'run_evaluated'
    assert sum(len(e['keys']) for e in events if e['event'] == 'reserved') == 4
    assert sum(len(e['responses']) for e in events if e['event'] == 'completed') == 4
    failure = json.loads((tmp_path/'failure.json').read_text())
    assert failure['counts']['completed'] == 4 and failure['counts']['reserved'] == 4
    assert not (tmp_path/'summary.json').exists()
