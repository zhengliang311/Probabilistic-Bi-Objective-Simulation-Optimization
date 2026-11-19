"""Run a fixed public sampling-design diagnostic with no observations or truth."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import sys
import time

from .sampling_design_information import (PublicInformation, GreedyInformationSequence,
    INITIAL_KEYS, diagnose_design, compare_designs, validate_keys)

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (60, 240, 960)
METHODS = ('existing_fixed_order', 'greedy_information_order')
TIME_LIMIT_SECONDS = 1800
EXPECTED_SCORES = 2520945
EXPECTED_STEPS = 954
PREDECESSORS = {
    'outputs/regression_joint_likelihood_serial/public_model.json': '8aa04692255e4b865f0c7033a77e73341856d9ca1ffe05575fd4237beabfff2e',
    'outputs/regression_joint_likelihood_serial/prepared_designs.json': '21ca2cae79b681f3f004d36b4c24e7677a5d8c810c02f300db98c0ad28a38829',
    'audit/regression_lr_delivery_validation.json': 'beefc8487a8e5b99ccae04752548730d48f201b2a717690a1e16c4727fa29045',
}
NEW_SOURCES = (
    'research_v3/run_sampling_design_information.py',
    'research_v3/sampling_design_information.py',
    'research_v3/tests/test_sampling_design_information.py',
    'research_v3/tests/test_sampling_design_runner.py',
    'reviews/sampling_design_protocol.md',
    'reviews/sampling_design_mathematical_review.md',
    'reviews/sampling_design_reference_index.md',
    'reviews/regression_sampling_design_candidate.md',
)
AUDITOR = 'reviews/audit_sampling_design_information.py'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path, value, *, replace=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w' if replace else 'x', encoding='utf-8', newline='\n') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')


def utc():
    return datetime.now(timezone.utc).isoformat()


def extract_public_field(text, name):
    """Decode only one named top-level field of the authenticated pretty JSON.

    Other fields are read as file text for source authentication, not decoded or
    supplied to the selector. The source digest fixes the expected formatting.
    """
    starts = list(re.finditer(r'^  "' + re.escape(name) + r'":\s*', text, re.M))
    if len(starts) != 1:
        raise ValueError('Require exactly one authenticated top-level public field: ' + name)
    value, _ = json.JSONDecoder().raw_decode(text, starts[0].end())
    return value


def public_inputs():
    for name, value in PREDECESSORS.items():
        if sha(ROOT/name) != value:
            raise ValueError('Previously delivered public source changed: ' + name)
    delivery = load(ROOT/'audit/regression_lr_delivery_validation.json')
    if delivery['status'] != 'passed':
        raise ValueError('A completed previous delivery is required')
    for name in tuple(PREDECESSORS)[:2]:
        if delivery['file_sha256'][name] != PREDECESSORS[name]:
            raise ValueError('Public inputs lack the previous delivery binding')
    text = (ROOT/'outputs/regression_joint_likelihood_serial/public_model.json').read_text(encoding='utf-8')
    features = extract_public_field(text, 'features')
    scales = extract_public_field(text, 'scales')
    public = PublicInformation(features, scales)
    controls = tuple(product(range(5), repeat=5))
    expected_features = tuple((F(1),) + tuple(F(i, 4) for i in row) for row in controls)
    expected_scales = []
    for row in controls:
        a, r, b, d, h = (F(i, 4) for i in row)
        expected_scales.append(F(13,25)-F(2,25)*r-F(3,50)*b-F(7,100)*d-F(1,25)*h+F(1,25)*a*(1-a))
    if public.features != expected_features or public.scales != tuple(expected_scales):
        raise ValueError('The public feature grid or relative scale shape changed')
    prepared = load(ROOT/'outputs/regression_joint_likelihood_serial/prepared_designs.json')
    old_order = tuple(prepared[str(BUDGETS[-1])]['sampling_keys'])
    validate_keys(public, old_order)
    if len(old_order) != BUDGETS[-1]:
        raise ValueError('Require the entire saved 960-point old prefix')
    for n in BUDGETS:
        if tuple(prepared[str(n)]['sampling_keys']) != old_order[:n]:
            raise ValueError('Saved budget prefixes are inconsistent')
    return {'features': features, 'scales': scales, 'candidate_keys': list(range(public.design_count)),
            'old_order_prefix960': list(old_order), 'budgets': list(BUDGETS),
            'public_identity': public.public_identity}


def _output_path(output):
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT.resolve()) or output == ROOT.resolve():
        raise ValueError('Use a dedicated output directory inside the research directory')
    return output


def prepare(output):
    output = _output_path(output)
    output.mkdir(parents=True, exist_ok=False)
    tick = time.monotonic()
    try:
        sources = {}
        for name in NEW_SOURCES:
            target = output/'source_snapshot'/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT/name).read_bytes())
            sources[name] = sha(target)
        inputs = public_inputs()
        protocol = {'role': 'deterministic_public_information_diagnostic_after_development',
            'methods': list(METHODS), 'budgets': list(BUDGETS), 'decision_dimensions': 5,
            'levels_per_dimension': [5]*5, 'design_count': 3125, 'mean_parameter_count': 6,
            'unknown_parameters_including_variance': 7, 'initial_keys': list(INITIAL_KEYS),
            'expected_added_steps': EXPECTED_STEPS, 'expected_candidate_scores': EXPECTED_SCORES,
            'expected_rows': 6, 'expected_same_budget_comparisons': 3,
            'compute_workers': 1, 'execution_body_time_limit_seconds': TIME_LIMIT_SECONDS,
            'deadline_scope': 'complete-step checks including six diagnostics and three comparisons; one operation may finish beyond the limit',
            'selection': 'exact maximum whitened determinant increment over all unused keys; exact ties choose smallest key',
            'design_scope': 'two fixed sequences, three budgets; no replicated sampling-design inference',
            'information_scope': 'physical h and whitened ell are distinct; all 63 principal minors for cross-method PSD',
            'failure_policy': 'preserve_prefix_and_failure_or_resource_limit; no_overwrite_no_automatic_retry',
            'response_values_parsed': 0, 'new_simulator_calls': 0, 'new_fits': 0, 'new_recommendations': 0,
            'new_source_hashes': sources, 'predecessor_hashes': PREDECESSORS,
            'environment': {'python': sys.version}}
        save(output/'protocol.json', protocol)
        save(output/'public_inputs.json', inputs)
        ready = {'new_source_hashes': sources, 'predecessor_hashes': PREDECESSORS,
            'input_hashes': {n: sha(output/n) for n in ('protocol.json', 'public_inputs.json')},
            'prepared_at_utc': utc(), 'preparation_seconds': time.monotonic()-tick,
            'response_values_parsed': 0, 'new_simulator_calls': 0, 'new_fits': 0, 'new_recommendations': 0}
        save(output/'ready.json', ready)
        return {'status': 'prepared', 'seconds': ready['preparation_seconds'], 'new_simulator_calls': 0}
    except Exception as exc:
        save(output/'preparation_failure.json', {'status': 'failed', 'exception': type(exc).__name__,
            'message': str(exc), 'created_at_utc': utc(), 'new_simulator_calls': 0})
        raise


def verify_prepared(output, pre_audit):
    ready = load(output/'ready.json')
    for name, value in ready['new_source_hashes'].items():
        if sha(ROOT/name) != value or sha(output/'source_snapshot'/name) != value:
            raise ValueError('Current or saved source changed: ' + name)
    if set(ready['new_source_hashes']) != set(NEW_SOURCES):
        raise ValueError('Incomplete new source inventory')
    if ready['predecessor_hashes'] != PREDECESSORS:
        raise ValueError('Unexpected previous public input identity')
    for name, value in ready['predecessor_hashes'].items():
        if sha(ROOT/name) != value:
            raise ValueError('Prior public input changed: ' + name)
    if set(ready['input_hashes']) != {'protocol.json', 'public_inputs.json'}:
        raise ValueError('Unexpected prepared input inventory')
    for name, value in ready['input_hashes'].items():
        if sha(output/name) != value:
            raise ValueError('Prepared input changed: ' + name)
    checked = load(pre_audit)
    if (checked['status'] != 'passed' or checked['prepared_ready_sha256'] != sha(output/'ready.json')
            or checked['audit_source_sha256'] != sha(ROOT/AUDITOR)):
        raise ValueError('Require an independent preparation check of this exact input and auditor')
    return ready


class ResourceLimitReached(RuntimeError):
    pass


def execute(output, pre_audit):
    output = _output_path(output)
    for name in ('started.json', 'selection_steps.jsonl', 'results.json', 'summary.json', 'failure.json', 'resource_limit.json'):
        if (output/name).exists():
            raise ValueError('Execution has already been started; preserve its outcome')
    ready = verify_prepared(output, Path(pre_audit))
    inputs = load(output/'public_inputs.json')
    if inputs != public_inputs():
        raise ValueError('Prepared public-only inputs differ from authenticated sources')
    public = PublicInformation(inputs['features'], inputs['scales'])
    old_order = tuple(inputs['old_order_prefix960'])
    if inputs['candidate_keys'] != list(range(public.design_count)):
        raise ValueError('The complete candidate grid must remain unchanged')
    tick = time.monotonic()
    started = {'started_at_utc': utc(), 'ready_sha256': sha(output/'ready.json'),
               'pre_audit_sha256': sha(pre_audit), 'pre_audit_path': str(Path(pre_audit).resolve()),
               'body_timer_excludes_pre_execution_source_checks': True}
    save(output/'started.json', started)
    counts = {'initial_design_keys': 0, 'steps_completed': 0, 'selection_records_saved': 0, 'candidate_scores_evaluated': 0,
        'rows_completed': 0, 'comparisons_completed': 0, 'response_values_parsed': 0,
        'new_simulator_calls': 0, 'new_fits': 0, 'new_recommendations': 0}
    seq = None
    rows, comparisons, records = [], [], {}

    def checkpoint(status):
        save(output/'checkpoint.json', {'status': status, 'counts': counts,
            'selected_keys': [] if seq is None else list(seq.selected_keys),
            'execution_body_seconds': time.monotonic()-tick, 'updated_at_utc': utc()}, replace=True)

    def guard():
        if time.monotonic()-tick >= TIME_LIMIT_SECONDS:
            raise ResourceLimitReached('The predeclared 1800-second execution-body resource limit was reached')

    try:
        guard()
        seq = GreedyInformationSequence(public, INITIAL_KEYS)
        counts['initial_design_keys'] = len(seq.selected_keys)
        save(output/'initial_state.json', seq.state_record())
        checkpoint('selecting')
        with (output/'selection_steps.jsonl').open('x', encoding='utf-8', newline='\n') as trace:
            while len(seq.selected_keys) < BUDGETS[-1]:
                guard()
                step_tick = time.monotonic()
                record = seq.step()
                record['step_seconds'] = time.monotonic()-step_tick
                record['elapsed_seconds'] = time.monotonic()-tick
                trace.write(json.dumps(record, ensure_ascii=False)+'\n')
                trace.flush()
                counts['selection_records_saved'] += 1
                counts['steps_completed'] = seq.steps_completed
                counts['candidate_scores_evaluated'] = seq.candidate_scores_evaluated
                checkpoint('selecting')
                if seq.steps_completed % 100 == 0:
                    print(json.dumps({'status': 'selecting', 'steps': seq.steps_completed,
                        'selected_keys': len(seq.selected_keys), 'seconds': time.monotonic()-tick}), flush=True)
                guard()
        save(output/'selected_order.json', seq.state_record())
        if counts['steps_completed'] != EXPECTED_STEPS or counts['candidate_scores_evaluated'] != EXPECTED_SCORES:
            raise ArithmeticError('The complete greedy sequence has unexpected work counts')
        for method, order in ((METHODS[0], old_order), (METHODS[1], seq.selected_keys)):
            for n in BUDGETS:
                guard()
                row_tick = time.monotonic()
                row = diagnose_design(public, order[:n])
                row.update({'method': method, 'diagnosis_seconds': time.monotonic()-row_tick})
                name = f'rows/{method}_n{n}.json'
                save(output/name, row)
                rows.append({'method': method, 'budget': n, 'path': name, 'sha256': sha(output/name)})
                records[method, n] = row
                counts['rows_completed'] += 1
                checkpoint('diagnosing')
                guard()
        for n in BUDGETS:
            guard()
            comparison_tick = time.monotonic()
            comparison = compare_designs(records[METHODS[0], n], records[METHODS[1], n])
            comparison['comparison_seconds'] = time.monotonic()-comparison_tick
            name = f'comparisons/n{n}.json'
            save(output/name, comparison)
            comparisons.append({'budget': n, 'path': name, 'sha256': sha(output/name)})
            counts['comparisons_completed'] += 1
            checkpoint('comparing')
            guard()
        save(output/'results.json', rows)
        summary = {'status': 'complete_public_information_diagnostic', 'counts': counts,
            'budgets': list(BUDGETS), 'methods': list(METHODS), 'public_identity': public.public_identity,
            'comparisons': comparisons, 'rows': rows,
            'execution_body_seconds': time.monotonic()-tick, 'completed_at_utc': utc(),
            'scope': 'six deterministic public-matrix rows, not new response or performance evidence',
            'selected_order_sha256': sha(output/'selected_order.json'),
            'selection_steps_sha256': sha(output/'selection_steps.jsonl'),
            'overall_research_goal_achieved': False, 'submission_ready': False}
        save(output/'summary.json', summary)
        checkpoint('complete')
        return {'status': summary['status'], 'counts': counts, 'seconds': summary['execution_body_seconds']}
    except Exception as exc:
        limited = isinstance(exc, ResourceLimitReached)
        status = 'resource_limit_incomplete' if limited else 'failed'
        if seq is not None:
            counts['steps_completed'] = seq.steps_completed
            counts['candidate_scores_evaluated'] = seq.candidate_scores_evaluated
        checkpoint(status)
        if seq is not None:
            save(output/'incomplete_state.json', seq.state_record())
        failure = {'status': status, 'exception': type(exc).__name__, 'message': str(exc),
            'counts': counts, 'execution_body_seconds': time.monotonic()-tick,
            'recorded_at_utc': utc(), 'no_automatic_retry': True}
        save(output/('resource_limit.json' if limited else 'failure.json'), failure)
        if limited:
            return failure
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('prepare', 'execute'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pre-audit', type=Path, default=Path('reviews/sampling_design_pre_execution_audit.json'))
    args = parser.parse_args()
    result = prepare(args.output) if args.mode == 'prepare' else execute(args.output, args.pre_audit)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
