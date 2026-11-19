"""UTF-8 continuation and durable simulation/recommendation boundaries."""
import json
from pathlib import Path
import sys
import uuid
import pytest

import run_research
from research_v3 import run_finite_reference as finite_runner


def fresh_path(name):
    # Explicit normal mkdir avoids Windows pytest-temporary-directory ACL issues.
    root = Path(__file__).resolve().parents[1] / 'audit' / 'execution_persistence_tests'
    root.mkdir(parents=True, exist_ok=True)
    return root / f'{name}_{uuid.uuid4().hex}'


def test_utf8_resume_skips_completed_jobs_without_rewriting_protocol(monkeypatch):
    folder = fresh_path('中文续跑')
    calls = []
    def completed_fixed_study(problem, family, instance, seed, config, sub):
        calls.append(True)
        rows = [{'label': '原始结果'}]
        run_research.atomic_json(sub / 'results.json', rows)
        return rows
    monkeypatch.setattr(run_research, 'fixed_study', completed_fixed_study)
    arguments = ['run_research.py', '--stage', 'fixed', '--output', str(folder),
                 '--instances', '1', '--seeds', '1', '--budgets', '1', '--families', 'sparse_aligned']
    monkeypatch.setattr(sys, 'argv', arguments)
    run_research.main()
    protocol_before = (folder / 'protocol.json').read_bytes()
    monkeypatch.setattr(sys, 'argv', arguments + ['--resume'])
    run_research.main()
    assert len(calls) == 1
    assert (folder / 'protocol.json').read_bytes() == protocol_before
    assert json.loads((folder / 'all_results.json').read_text(encoding='utf-8')) == [{'label': '原始结果'}]


def test_finite_runner_refuses_any_existing_output_without_touching_it():
    folder = fresh_path('existing')
    folder.mkdir()
    marker = folder / 'summary.json'
    marker.write_text('old summary', encoding='utf-8')
    with pytest.raises(FileExistsError):
        finite_runner.run(folder, seeds=1, budget=1, evaluation_draws=1)
    assert marker.read_text(encoding='utf-8') == 'old summary'
    assert sorted(p.name for p in folder.iterdir()) == ['summary.json']


def test_finite_raw_response_and_recommendation_persist_before_dependent_operations(monkeypatch):
    folder = fresh_path('finite_boundaries')
    original_observe = finite_runner.GaussianEnvironment.observe
    original_update = finite_runner.FiniteReferenceLearner.observe
    original_evaluate = finite_runner.GaussianEnvironment.evaluate
    def events():
        return [json.loads(line) for line in (folder / 'execution_events.jsonl').read_text(encoding='utf-8').splitlines()]
    def observe(environment, key):
        previous = events()[-1]
        assert previous['state'] == 'online_reserved' and previous['key'] == key
        assert len(previous['pre_response_log_mixture_weights']) == 24
        return original_observe(environment, key)
    def update(learner, key, response):
        previous = events()[-1]
        assert previous['state'] == 'online_completed'
        assert previous['joint_raw_response'] == response.tolist()
        return original_update(learner, key, response)
    def evaluate(environment, recommendation, **kwargs):
        records = events()
        assert records[-1]['state'] == 'evaluation_reserved'
        frozen = [r for r in records if r['state'] == 'recommendation_frozen'][-1]
        value = json.loads((folder / frozen['recommendation_relative_path']).read_text(encoding='utf-8'))
        assert value['recommendation']['keys'] == list(recommendation.keys)
        return original_evaluate(environment, recommendation, **kwargs)
    monkeypatch.setattr(finite_runner.GaussianEnvironment, 'observe', observe)
    monkeypatch.setattr(finite_runner.FiniteReferenceLearner, 'observe', update)
    monkeypatch.setattr(finite_runner.GaussianEnvironment, 'evaluate', evaluate)
    result = finite_runner.run(folder, seeds=1, budget=1, evaluation_draws=2)
    assert result['total_online_calls'] == 4
    assert result['persistence_counts']['online_completed'] == 4
    assert len(result['source_hashes']) == 2 and 'numpy' in result['environment']
    assert len(list((folder / 'recommendations').glob('*.json'))) == 4


def test_failed_finite_attempt_is_durable_charged_and_cannot_be_replayed(monkeypatch):
    folder = fresh_path('finite_failure')
    def failure(environment, key):
        raise RuntimeError('injected simulation failure')
    monkeypatch.setattr(finite_runner.GaussianEnvironment, 'observe', failure)
    with pytest.raises(RuntimeError):
        finite_runner.run(folder, seeds=1, budget=1, evaluation_draws=1)
    failure_record = json.loads((folder / 'failure.json').read_text(encoding='utf-8'))
    assert failure_record['counts']['online_attempts'] == 1
    assert failure_record['counts']['online_completed'] == 0
    states = [json.loads(line)['state'] for line in (folder / 'execution_events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert states == ['online_reserved', 'online_failed']
    with pytest.raises(FileExistsError):
        finite_runner.run(folder, seeds=1, budget=1, evaluation_draws=1)
