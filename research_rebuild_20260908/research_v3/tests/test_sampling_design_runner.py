"""Small synthetic input-integrity and execution-lifecycle checks; no responses."""
import json
from pathlib import Path
from uuid import uuid4

import pytest

from research_v3 import run_sampling_design_information as runner
from research_v3.sampling_design_information import PublicInformation


@pytest.fixture
def deployment(monkeypatch):
    root = runner.ROOT/'reviews/sampling_runner_unit_fixtures'/uuid4().hex
    root.mkdir(parents=True)
    (root/'code.py').write_text('# synthetic source\n', encoding='utf-8')
    (root/'audit.py').write_text('# synthetic auditor\n', encoding='utf-8')
    (root/'previous.json').write_text('{}\n', encoding='utf-8')
    monkeypatch.setattr(runner, 'ROOT', root)
    monkeypatch.setattr(runner, 'NEW_SOURCES', ('code.py',))
    monkeypatch.setattr(runner, 'AUDITOR', 'audit.py')
    monkeypatch.setattr(runner, 'PREDECESSORS', {'previous.json': runner.sha(root/'previous.json')})
    monkeypatch.setattr(runner, 'BUDGETS', (6, 7, 8))
    monkeypatch.setattr(runner, 'INITIAL_KEYS', (0, 1, 2, 3, 4, 5))
    monkeypatch.setattr(runner, 'EXPECTED_STEPS', 2)
    monkeypatch.setattr(runner, 'EXPECTED_SCORES', 5)
    phi = [[1, 0, 0, 0, 0, 0]]
    phi += [[1] + [int(i == j) for j in range(5)] for i in range(5)]
    phi += [[1, 1, 1, 1, 1, 1], [1, '1/2', '1/2', '1/2', '1/2', '1/2'], [1, 1, 0, 1, 0, 1]]
    public = PublicInformation(phi, [1]*9)
    inputs = {'features': phi, 'scales': [1]*9, 'candidate_keys': list(range(9)),
              'old_order_prefix960': list(range(8)), 'budgets': [6, 7, 8],
              'public_identity': public.public_identity}
    monkeypatch.setattr(runner, 'public_inputs', lambda: inputs)
    output = root/'output'
    runner.prepare(output)
    pre = root/'pre.json'
    runner.save(pre, {'status': 'passed', 'prepared_ready_sha256': runner.sha(output/'ready.json'),
                      'audit_source_sha256': runner.sha(root/'audit.py')})
    return root, output, pre


def test_success_retains_every_step_and_six_rows(deployment):
    _, output, pre = deployment
    result = runner.execute(output, pre)
    assert result['status'] == 'complete_public_information_diagnostic'
    counts = result['counts']
    assert counts['steps_completed'] == counts['selection_records_saved'] == 2
    assert counts['candidate_scores_evaluated'] == 5
    assert counts['rows_completed'] == 6 and counts['comparisons_completed'] == 3
    assert all(counts[k] == 0 for k in ('response_values_parsed', 'new_simulator_calls', 'new_fits', 'new_recommendations'))
    steps = [json.loads(line) for line in (output/'selection_steps.jsonl').read_text().splitlines()]
    assert len(steps) == 2 and [r['budget_after'] for r in steps] == [7, 8]
    for row in runner.load(output/'results.json'):
        assert runner.sha(output/row['path']) == row['sha256']
        detail = runner.load(output/row['path'])
        assert detail['rank_exact'] == 6 and len(detail['h_exact']) == 9
    assert not (output/'failure.json').exists()


@pytest.mark.parametrize('which', ['current_source', 'snapshot_source', 'public_input', 'predecessor', 'auditor', 'pre_ready', 'pre_status'])
def test_mutated_provenance_refuses_before_start(deployment, which):
    root, output, pre = deployment
    files = {'current_source': root/'code.py', 'snapshot_source': output/'source_snapshot/code.py',
             'public_input': output/'public_inputs.json', 'predecessor': root/'previous.json', 'auditor': root/'audit.py'}
    if which in files:
        with files[which].open('a', encoding='utf-8') as handle:
            handle.write(' ')
    else:
        data = runner.load(pre)
        data['prepared_ready_sha256' if which == 'pre_ready' else 'status'] = 'changed'
        runner.save(pre, data, replace=True)
    with pytest.raises(ValueError):
        runner.execute(output, pre)
    assert not (output/'started.json').exists()


def test_existing_preparation_is_never_overwritten(deployment):
    _, output, _ = deployment
    before = runner.sha(output/'ready.json')
    with pytest.raises(FileExistsError):
        runner.prepare(output)
    assert runner.sha(output/'ready.json') == before


def test_second_execution_is_refused(deployment):
    _, output, pre = deployment
    runner.execute(output, pre)
    before = runner.sha(output/'summary.json')
    with pytest.raises(ValueError):
        runner.execute(output, pre)
    assert runner.sha(output/'summary.json') == before


def test_resource_limit_keeps_incomplete_state_without_success(deployment, monkeypatch):
    _, output, pre = deployment
    monkeypatch.setattr(runner, 'TIME_LIMIT_SECONDS', 0)
    result = runner.execute(output, pre)
    assert result['status'] == 'resource_limit_incomplete'
    assert result['counts']['steps_completed'] == 0
    assert (output/'resource_limit.json').exists()
    assert not (output/'summary.json').exists()
    with pytest.raises(ValueError):
        runner.execute(output, pre)


def test_failure_after_committed_step_reports_actual_counts(deployment, monkeypatch):
    _, output, pre = deployment
    original = runner.GreedyInformationSequence.step

    def step_then_fail(self):
        original(self)
        raise ArithmeticError('synthetic failure after an exact commit')

    monkeypatch.setattr(runner.GreedyInformationSequence, 'step', step_then_fail)
    with pytest.raises(ArithmeticError):
        runner.execute(output, pre)
    failure = runner.load(output/'failure.json')
    assert failure['counts']['steps_completed'] == 1
    assert failure['counts']['candidate_scores_evaluated'] == 3
    assert failure['counts']['selection_records_saved'] == 0
    assert len(runner.load(output/'incomplete_state.json')['sampling_keys']) == 7
    assert not (output/'summary.json').exists()


def test_only_requested_field_is_decoded():
    text = '{\n  "features": [["1", "1/4"]],\n  "unused": NOT_VALID_JSON,\n  "scales": ["1/2"]\n}'
    assert runner.extract_public_field(text, 'features') == [['1', '1/4']]
    assert runner.extract_public_field(text, 'scales') == ['1/2']


@pytest.mark.parametrize('text', ['{}', '{\n  "scales": [1],\n  "scales": [2]\n}'])
def test_missing_or_duplicate_public_field_rejected(text):
    with pytest.raises(ValueError):
        runner.extract_public_field(text, 'scales')


def test_output_cannot_escape_workspace(deployment):
    root, _, _ = deployment
    with pytest.raises(ValueError):
        runner.prepare(root.parent/'not_this_fixture')
