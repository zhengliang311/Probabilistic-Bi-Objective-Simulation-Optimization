"""Execution-lifecycle tests using fake caches, inference and evaluation only.

No formal normal generator is created or drawn. Files live in explicitly named
synthetic fixture directories; their mock outcomes are not research results.
"""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from research_v3 import run_sampling_design_performance as runner
from research_v3.certified_numeric import Interval


def fixture_root():
    path = Path(__file__).resolve().parents[2] / 'reviews/sampling_performance_runner_unit_fixtures' / uuid4().hex
    path.mkdir(parents=True)
    return path


def forbid_rng(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Lifecycle tests must never construct the formal random generator')
    monkeypatch.setattr(runner.np.random, 'Generator', forbidden)
    monkeypatch.setattr(runner.np.random, 'SeedSequence', forbidden)


class FakeDesign:
    def __init__(self, public, keys):
        self.public = public
        self.sampling_keys = tuple(keys)

    def as_dict(self):
        return {'prepared_identity': 'synthetic-' + '-'.join(map(str, self.sampling_keys)),
                'sampling_keys': list(self.sampling_keys),
                'precision_matrix_exact': [['1']], 'inverse_precision_exact': [['1']]}


@pytest.fixture
def prepared(monkeypatch):
    forbid_rng(monkeypatch)
    root = fixture_root()
    monkeypatch.setattr(runner, 'ROOT', root)
    monkeypatch.setattr(runner, 'PREVIOUS', 'old_information')
    monkeypatch.setattr(runner, 'LR', 'old_lr')
    monkeypatch.setattr(runner, 'AUDITOR', 'auditor.py')
    monkeypatch.setattr(runner, 'SOURCES', ('code.py',))
    (root / 'code.py').write_text('# synthetic source\n', encoding='utf-8')
    (root / 'auditor.py').write_text('# synthetic auditor\n', encoding='utf-8')
    features = tuple((F(1), *(F(v, 4) for v in x)) for x in product(range(5), repeat=5))
    public = SimpleNamespace(features=features, scales=(F(1),)*3125,
                             public_identity='regression-schema-identity')
    record = {'features': [[str(x) for x in row] for row in features], 'scales': ['1']*3125}
    old = list(range(960))
    new = list(range(960, 1020)) + list(range(17)) + list(range(1020, 1183)) + list(range(17, 293)) + list(range(1183, 1627))
    orders = dict(zip(runner.METHODS, (old, new)))
    runner.save(root/'old_lr/public_model.json', record)
    runner.save(root/'old_lr/calibration.json', {str(n): {} for n in runner.BUDGETS})
    runner.save(root/'old_lr/evaluation_inputs/geometry.json', {'worlds': [{}, {}, {}]})
    runner.save(root/'old_information/public_inputs.json', record | {'public_identity': 'information-only-identity'})
    runner.save(root/'old_information/selected_order.json', {'sampling_keys': new, 'public_identity': 'information-only-identity'})
    runner.save(root/'reviews/sampling_design_output_independent_audit.json', {'status': 'passed'})
    row_hashes = {}
    for method in runner.METHODS:
        hashes = []
        for n in runner.BUDGETS:
            path = root/f'old_information/rows/{method}_n{n}.json'
            runner.save(path, {'sampling_keys': orders[method][:n], 'public_identity': 'information-only-identity',
                              'precision_matrix_exact': [['1']], 'covariance_factor_exact': [['1']]})
            hashes.append(runner.sha(path))
        row_hashes[method] = tuple(hashes)
    monkeypatch.setattr(runner, 'ROW_HASHES', row_hashes)
    names = ('old_lr/public_model.json', 'old_lr/calibration.json', 'old_lr/evaluation_inputs/geometry.json',
             'old_information/public_inputs.json', 'old_information/selected_order.json',
             'reviews/sampling_design_output_independent_audit.json')
    monkeypatch.setattr(runner, 'PINS', {name: runner.sha(root/name) for name in names})
    monkeypatch.setattr(runner, 'public_model', lambda record: public)
    monkeypatch.setattr(runner, 'prepare_design', lambda p, keys: FakeDesign(p, keys))
    def no_cache(*args, **kwargs):
        raise AssertionError('prepare must not instantiate even a fake response cache')
    monkeypatch.setattr(runner, 'SharedResponseCache', no_cache)
    output = root/'output'
    runner.prepare(output)
    pre = root/'pre.json'
    ready = runner.load(output/'ready.json')
    runner.save(pre, {'status': 'passed', 'prepared_ready_sha256': runner.sha(output/'ready.json'),
                     'audit_source_sha256': runner.sha(root/'auditor.py'), 'prepared_input_hashes': ready['input_hashes']})
    return root, output, pre, public


def test_prepare_bridges_distinct_information_and_regression_identities_without_rng(prepared):
    _, output, pre, _ = prepared
    ready = runner.authenticate(output, pre)
    assert ready['new_scalar_calls'] == 0
    assert ready['old_response_values_parsed'] == ready['old_statistics_imported'] == 0
    assert runner.load(output/'protocol.json')['overlap_by_budget'] == [0, 17, 293]
    designs = runner.load(output/'prepared_designs.json')
    assert len(designs) == 2 and all(len(d) == 3 for d in designs.values())


@pytest.mark.parametrize('which', ['current_source', 'snapshot_source', 'input', 'predecessor',
                                  'auditor', 'audit_status', 'audit_ready', 'audit_inputs'])
def test_authentication_rejects_changes_before_any_world_start(prepared, which):
    root, output, pre, _ = prepared
    paths = {'current_source': root/'code.py', 'snapshot_source': output/'source_snapshot/code.py',
             'input': output/'orders.json', 'predecessor': root/'old_lr/public_model.json', 'auditor': root/'auditor.py'}
    if which in paths:
        with paths[which].open('a', encoding='utf-8') as handle:
            handle.write(' ')
    else:
        value = runner.load(pre)
        field = {'audit_status': 'status', 'audit_ready': 'prepared_ready_sha256', 'audit_inputs': 'prepared_input_hashes'}[which]
        value[field] = 'changed'
        pre.write_text(json.dumps(value), encoding='utf-8')
    with pytest.raises(ValueError):
        runner.execute_world(output, 0, pre)
    assert not (output/'worlds').exists()


def test_preparation_refuses_existing_output(prepared):
    _, output, _, _ = prepared
    before = runner.sha(output/'ready.json')
    with pytest.raises(FileExistsError):
        runner.prepare(output)
    assert runner.sha(output/'ready.json') == before


@pytest.fixture
def pair_setup(monkeypatch):
    forbid_rng(monkeypatch)
    root = fixture_root()
    monkeypatch.setattr(runner, 'ROOT', root)
    monkeypatch.setattr(runner, 'BUDGETS', (2, 3, 4))
    output = root/'output'; shard = output/'worlds/world0'
    shard.mkdir(parents=True)
    runner.save(output/'evaluation_inputs/geometry.json', {'worlds': [{'synthetic_truth': True}]*3})
    public = SimpleNamespace(features=((1, 0, 0, 0, 0, 0),)*7, scales=(F(1),)*7,
                             public_identity='synthetic-public')
    orders = {runner.METHODS[0]: (0, 2, 4, 6), runner.METHODS[1]: (1, 2, 5, 6)}
    designs = {m: {n: FakeDesign(public, keys[:n]) for n in runner.BUDGETS} for m, keys in orders.items()}
    state = {'caches': [], 'statistics': [], 'infer_calls': [], 'evaluations': 0, 'fail_draw': None,
             'fail_infer': None, 'test_source': False, 'bad_prefix': False}

    class FakeCache:
        def __init__(self, *args):
            self.normal_source = 'injected_test_source' if state['test_source'] else 'numpy_generator_standard_normal'
            self.union_keys = (0, 1, 2, 4, 5, 6)
            self.seed_entropy = (0, 999999, 0, 0)  # Explicit mock metadata, never a formal stream.
            self.stream_id = 'synthetic-cache'
            self.draws = 0; self.attempts = 0; self.views = []; self.failed = False
            state['caches'].append(self)

        @property
        def complete(self):
            return self.draws == len(self.union_keys)

        def draw_next(self):
            assert (shard/'reservation/rep00.json').exists()
            log = (shard/'events.jsonl').read_text(encoding='utf-8')
            assert 'raw_reserved' in log
            self.attempts += 1
            if state['fail_draw'] == self.attempts:
                self.failed = True
                raise OSError('synthetic scalar-source failure')
            key = self.union_keys[self.draws]; self.draws += 1
            return {'world_index': 0, 'replication': 0, 'key': key,
                    'scalar_call_index': self.draws, 'standard_normal_hex': (0.).hex(),
                    'response_hex': float(key / 16).hex(), 'normal_source': 'synthetic_test_double'}

        def prefix_view(self, method, n):
            assert self.complete
            keys = orders[method][:n]
            self.views.append((method, keys))
            if state['bad_prefix']:
                keys = tuple(reversed(keys))
            return tuple((key, float(key/16)) for key in keys)

        def counts(self):
            reads = sum(len(k) for _, k in self.views)
            unique = {(m, k) for m, keys in self.views for k in keys}
            return {'new_scalar_responses': self.draws, 'scalar_calls_attempted': self.attempts,
                    'scalar_draws_completed': self.draws, 'prefix_views_created': len(self.views),
                    'view_response_reads': reads, 'unique_method_key_reads': len(unique),
                    'repeated_budget_view_reads': reads-len(unique), 'failed': self.failed}

    class FakeStatistics:
        def __init__(self, passed_public):
            assert passed_public is public
            self.keys = []; self.observed = []
            state['statistics'].append(self)

        def observe(self, key, response):
            assert key not in self.keys and type(response) is float
            self.keys.append(key); self.observed.append((key, response))

        def snapshot(self, design):
            assert tuple(self.keys) == design.sampling_keys
            return {'coefficient_intervals': (Interval.point(0),)*6,
                    'sse': Interval.point(1), 'sse_natural': Interval.point(1),
                    'sse_nonnegative_intersection_applied': False}

    def fake_infer(passed_public, snapshot, design, calibration, **kwargs):
        assert passed_public is public and set(snapshot) == {'coefficient_intervals', 'sse', 'sse_natural', 'sse_nonnegative_intersection_applied'}
        assert set(kwargs) == {'optimization_tolerance', 'max_evaluations_per_design', 'quantum'}
        state['infer_calls'].append(design.sampling_keys)
        if state['fail_infer'] == len(state['infer_calls']):
            raise ArithmeticError('synthetic inference failure')
        return {'regression_rank': 6, 'budget': len(design.sampling_keys), 'recommended_keys': [0], 'accepted_keys': [0],
                'upper_risk_grid': [-1]*7, 'evaluations_per_design': [1]*7, 'nonconverged_design_count': 0,
                'missing_finite_lower_count': 0, 'empty_parameter_intersection': False, 'numerical_abstention': False,
                'ambiguous_numeric_designs_abstained': 0}

    original_load = runner.load
    def guarded_load(path):
        path = Path(path)
        if path == output/'evaluation_inputs/geometry.json':
            assert len(list((shard/'recommendations').glob('*.json'))) == 6
            assert 'all_six_recommendations_saved' in (shard/'events.jsonl').read_text(encoding='utf-8')
        return original_load(path)

    def fake_evaluate(passed_public, rec, truth):
        assert len(list((shard/'recommendations').glob('*.json'))) == 6
        assert truth == {'synthetic_truth': True}
        state['evaluations'] += 1
        return {'unsafe': False, 'empty': False, 'accepted_count': 1,
                'empty_parameter_intersection': False, 'numerical_abstention': False,
                'ambiguous_numeric_designs_abstained': 0, 'feasible_hypervolume_exact': '1/2',
                'relative_hypervolume_exact': '1', 'feasible_hypervolume_loss_exact': '0',
                'safe_quality_success': {r: True for r in ('1/2', '4/5', '9/10', '1')}}

    monkeypatch.setattr(runner, 'SharedResponseCache', FakeCache)
    monkeypatch.setattr(runner, 'RegressionStatistics', FakeStatistics)
    monkeypatch.setattr(runner, 'recommend_from_snapshot', fake_infer)
    monkeypatch.setattr(runner, 'evaluate', fake_evaluate)
    monkeypatch.setattr(runner, 'load', guarded_load)
    return output, shard, public, orders, designs, state


def call_pair(setup):
    output, shard, public, orders, designs, _ = setup
    with (shard/'events.jsonl').open('a', encoding='utf-8') as journal:
        return runner.run_pair(output, shard, 0, 0, public, orders, designs,
                               {str(n): {} for n in runner.BUDGETS}, journal, runner.time.monotonic())


def test_pair_reserves_before_draws_uses_only_incremental_own_prefix_and_saves_six_before_truth(pair_setup):
    _, shard, _, orders, _, state = pair_setup
    rows, counts = call_pair(pair_setup)
    assert len(rows) == 6 and state['evaluations'] == 6
    assert counts['new_scalar_responses'] == 6
    assert counts['new_statistics_updates'] == 8
    assert counts['view_response_reads'] == 18 and counts['unique_method_key_reads'] == 8
    assert [s.keys for s in state['statistics']] == [list(orders[m]) for m in runner.METHODS]
    assert all(len(s.observed) == 4 for s in state['statistics'])
    expected = [orders[m][:n] for m in runner.METHODS for n in runner.BUDGETS]
    assert state['infer_calls'] == expected
    assert all(r['reliable_point_evaluations'] == 7 and r['complete_risk_grid_design_count'] == 7 for r in rows)
    events = [json.loads(line) for line in (shard/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert events[0]['event'] == 'raw_reserved'
    assert sum(e['event'] == 'recommendation_saved' for e in events) == 6
    assert next(i for i, e in enumerate(events) if e['event'] == 'all_six_recommendations_saved') < next(
        i for i, e in enumerate(events) if e['event'] == 'evaluation_saved')


def test_injected_test_source_is_rejected_before_any_reservation_or_draw(pair_setup):
    _, shard, _, _, _, state = pair_setup
    state['test_source'] = True
    with pytest.raises(ValueError, match='test random source'):
        call_pair(pair_setup)
    assert state['caches'][0].draws == 0
    assert not (shard/'reservation').exists()


@pytest.mark.parametrize('failure_kind', ['draw', 'inference', 'prefix'])
def test_pair_failure_preserves_returned_raw_and_never_redraws_identity(pair_setup, failure_kind):
    _, shard, _, _, _, state = pair_setup
    if failure_kind == 'draw': state['fail_draw'] = 3
    elif failure_kind == 'inference': state['fail_infer'] = 2
    else: state['bad_prefix'] = True
    with pytest.raises((OSError, ArithmeticError, ValueError)):
        call_pair(pair_setup)
    failure = json.loads((shard/'pair_failures/rep00.json').read_text(encoding='utf-8'))
    raw = [json.loads(line) for line in (shard/'raw/rep00.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(raw) == (2 if failure_kind == 'draw' else 6)
    assert failure['cache_counts']['new_scalar_responses'] == len(raw)
    assert failure['last_returned_record'] == raw[-1]
    assert state['evaluations'] == 0 and not (shard/'evaluations').exists()
    raw_hash = runner.sha(shard/'raw/rep00.jsonl')
    with pytest.raises(FileExistsError):
        call_pair(pair_setup)
    assert runner.sha(shard/'raw/rep00.jsonl') == raw_hash
    assert state['caches'][-1].draws == 0


@pytest.mark.parametrize('stage', ['raw', 'inference'])
def test_body_limit_preserves_partial_pair_and_prevents_further_draw_or_evaluation(pair_setup, monkeypatch, stage):
    """A clock double crosses the fixed limit after two returns, never real sleep."""
    output, shard, public, orders, designs, state = pair_setup
    def clock():
        reached = (bool(state['caches']) and state['caches'][0].draws >= 2
                   if stage == 'raw' else len(state['infer_calls']) >= 2)
        return runner.BODY_SECONDS+1 if reached else 0
    monkeypatch.setattr(runner.time, 'monotonic', clock)
    with (shard/'events.jsonl').open('a', encoding='utf-8') as journal:
        with pytest.raises(TimeoutError, match='execution-body limit'):
            runner.run_pair(output, shard, 0, 0, public, orders, designs,
                            {str(n): {} for n in runner.BUDGETS}, journal, 0)
    raw_path = shard/'raw/rep00.jsonl'
    raw = [json.loads(line) for line in raw_path.read_text(encoding='utf-8').splitlines()]
    expected_raw, expected_recs = (2, 0) if stage == 'raw' else (6, 2)
    assert len(raw) == expected_raw and state['caches'][0].draws == expected_raw
    assert len(list((shard/'recommendations').glob('*.json'))) == expected_recs
    assert len(state['infer_calls']) == expected_recs and state['evaluations'] == 0
    assert 'all_six_recommendations_saved' not in (shard/'events.jsonl').read_text(encoding='utf-8')
    assert not (shard/'evaluations').exists()
    failure = runner.load(shard/'pair_failures/rep00.json')
    assert failure['exception_type'] == 'TimeoutError'
    assert failure['cache_counts']['new_scalar_responses'] == expected_raw
    assert failure['last_returned_record'] == raw[-1]
    raw_hash = runner.sha(raw_path)
    # With the same world deadline, the next pair is rejected before construction.
    with (shard/'events.jsonl').open('a', encoding='utf-8') as journal:
        with pytest.raises(TimeoutError):
            runner.run_pair(output, shard, 0, 1, public, orders, designs,
                            {str(n): {} for n in runner.BUDGETS}, journal, 0)
    assert len(state['caches']) == 1 and runner.sha(raw_path) == raw_hash
    assert not (shard/'reservation/rep01.json').exists()


def test_world_directory_is_unique_even_after_failure(prepared, monkeypatch):
    _, output, pre, public = prepared
    monkeypatch.setattr(runner, 'public_model', lambda record: public)
    monkeypatch.setattr(runner, 'load_prepared_design', lambda p, rec: FakeDesign(p, rec['sampling_keys']))
    calls = []
    def failed_pair(*args, **kwargs):
        calls.append(True)
        raise RuntimeError('synthetic execution failure before any draw')
    monkeypatch.setattr(runner, 'run_pair', failed_pair)
    with pytest.raises(RuntimeError):
        runner.execute_world(output, 0, pre)
    shard = output/'worlds/world0'
    assert runner.load(shard/'failure.json')['completed_replications'] == 0
    assert not (shard/'complete.json').exists()
    with pytest.raises(FileExistsError):
        runner.execute_world(output, 0, pre)
    assert len(calls) == 1


def test_collect_requires_every_complete_world(prepared):
    _, output, _, _ = prepared
    with pytest.raises(FileNotFoundError):
        runner.collect(output)
    assert not (output/'results.json').exists() and not (output/'summary.json').exists()


def make_fake_world_outputs(output):
    """Metadata fixture only; no raw response or recommendation is generated."""
    for w in range(3):
        shard = output/f'worlds/world{w}'
        shard.mkdir(parents=True)
        runner.save(shard/'mock_rec.json', {'role': 'synthetic-hash-fixture'})
        runner.save(shard/'mock_stat.json', {'role': 'synthetic-hash-fixture'})
        (shard/'events.jsonl').write_text('{}\n', encoding='utf-8')
        rows = [{'world_index': w, 'replication': r, 'budget': n, 'method': m, 'inference_seconds': 0,
                 'recommendation_path': 'mock_rec.json', 'recommendation_sha256': runner.sha(shard/'mock_rec.json'),
                 'statistics_path': 'mock_stat.json', 'statistics_sha256': runner.sha(shard/'mock_stat.json')}
                for r in range(64) for n in runner.BUDGETS for m in runner.METHODS]
        counts = [{'new_statistics_updates': 1920, 'view_response_reads': 2520,
                   'unique_method_key_reads': 1920, 'repeated_budget_view_reads': 600} for _ in range(64)]
        summary = {'status': 'completed', 'world_index': w, 'replications_completed': 64,
                   'new_scalar_responses': 1627*64, 'pair_counts': counts, 'body_seconds': 1.,
                   'started_timestamp_ns': 100, 'finished_timestamp_ns': 1000000100,
                   'inference_seconds_sum': 0.}
        runner.save(shard/'results.json', rows); runner.save(shard/'summary.json', summary)
        runner.save(shard/'complete.json', {'status': 'completed', 'world_index': w,
                    'ready_sha256': runner.sha(output/'ready.json'),
                    'results_sha256': runner.sha(shard/'results.json'),
                    'summary_sha256': runner.sha(shard/'summary.json'),
                    'events_sha256': runner.sha(shard/'events.jsonl')})


def test_collect_complete_identity_counts_and_refuse_second_collection(prepared, monkeypatch):
    _, output, _, _ = prepared
    make_fake_world_outputs(output)
    observed = []
    def fake_summary(rows):
        observed.extend(rows)
        return {'scope': 'synthetic collect-only fixture, not a statistical result'}
    monkeypatch.setattr(runner, 'summarize_results', fake_summary)
    result = runner.collect(output)
    assert len(observed) == 1152 and result['new_scalar_responses'] == 312384
    summary = runner.load(output/'summary.json')
    assert summary['view_response_reads'] == 483840 and summary['unique_method_key_reads'] == 368640
    assert summary['repeated_budget_view_reads'] == 115200
    with pytest.raises(FileExistsError):
        runner.collect(output)


@pytest.mark.parametrize('change', ['incomplete_world', 'duplicate_row', 'wrong_world',
                                  'tampered_event', 'tampered_recommendation', 'escaped_statistics', 'wrong_ready'])
def test_collect_rejects_incomplete_or_changed_shards(prepared, monkeypatch, change):
    _, output, _, _ = prepared
    make_fake_world_outputs(output)
    monkeypatch.setattr(runner, 'summarize_results', lambda rows: {})
    shard = output/'worlds/world1'
    if change == 'incomplete_world': runner.save(shard/'failure.json', {'status': 'failed'})
    elif change in ('duplicate_row', 'wrong_world', 'escaped_statistics'):
        rows = runner.load(shard/'results.json')
        if change == 'duplicate_row': rows[-1] = rows[0]
        elif change == 'wrong_world': rows[0]['world_index'] = 2
        else: rows[0]['statistics_path'] = '../../../outside.json'
        (shard/'results.json').write_text(json.dumps(rows), encoding='utf-8')
        complete = runner.load(shard/'complete.json'); complete['results_sha256'] = runner.sha(shard/'results.json')
        (shard/'complete.json').write_text(json.dumps(complete), encoding='utf-8')
    elif change == 'wrong_ready':
        complete = runner.load(shard/'complete.json'); complete['ready_sha256'] = 'different-study'
        (shard/'complete.json').write_text(json.dumps(complete), encoding='utf-8')
    else:
        path = shard/('events.jsonl' if change == 'tampered_event' else 'mock_rec.json')
        with path.open('a', encoding='utf-8') as handle:
            handle.write(' ')
    with pytest.raises(ValueError):
        runner.collect(output)
    assert not (output/'complete.json').exists() and not (output/'results.json').exists()
