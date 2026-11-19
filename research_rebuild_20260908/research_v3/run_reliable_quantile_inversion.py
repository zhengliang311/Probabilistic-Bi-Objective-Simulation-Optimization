"""Two bounded deterministic calibrations; no simulation evaluations are taken."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time
import traceback

from .directional_quantile_moment_switch import build_public_geometry, clear_numerical_caches
from .reliable_quantile_inversion import invert_quantile, cdf_decision

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / 'outputs/reliable_quantile_inversion'
PRIOR = ROOT / 'outputs/moment_switch_quantile_feasibility'
SECONDS, LEAVES = 120.0, 65536
ZERO_COUNTS = dict(new_scalar_responses=0, old_response_values_parsed=0,
                   new_statistical_fits=0, new_recommendations=0,
                   new_performance_evaluations=0, real_domain_calibrations=0,
                   random_generator_calls=0)
SOURCE_NAMES = (
    'research_v3/run_reliable_quantile_inversion.py',
    'research_v3/reliable_quantile_inversion.py',
    'research_v3/directional_quantile_moment_switch.py',
    'research_v3/directional_quantile_second_order.py',
    'research_v3/directional_quantile_numeric.py',
    'research_v3/certified_numeric.py',
    'reviews/reliable_quantile_inversion_protocol.md',
    'reviews/reliable_quantile_inversion_theory_contract.md',
    'reviews/reliable_quantile_inversion_criteria_review.md',
    'reviews/reliable_quantile_inversion_budget_review.md',
    'reviews/reliable_quantile_inversion_audit_design_review.md',
)
EVIDENCE_NAMES = (
    'audit/reliable_quantile_inversion_preservation_precheck.json',
    'reviews/reliable_quantile_inversion_theory_contract_check.json',
    'reviews/reliable_quantile_inversion_pre_execution_review.json',
    'audit/reliable_quantile_inversion_pytest_result.json',
)
PRIOR_NAMES = tuple('outputs/moment_switch_quantile_feasibility/' + name for name in (
    'complete.json', 'summary.json', 'rank1/result.json', 'rank2/result.json',
    'rank1/geometry.json', 'rank2/geometry.json')) + (
    'reviews/moment_switch_quantile_output_independent_audit.json',
    'reviews/directional_quantile_reference_integrals.json',
)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def serial(value):
    if isinstance(value, (F, Decimal)):
        return str(value)
    if isinstance(value, dict):
        return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(v) for v in value]
    return value


def save(path, record):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('x', encoding='utf-8') as stream:
        json.dump(serial(record), stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def initial_evidence(rank, prior=PRIOR, audit_path=None):
    """Authenticate already audited endpoint files; never recompute an old CDF."""
    prior = Path(prior)
    audit_path = ROOT / 'reviews/moment_switch_quantile_output_independent_audit.json' if audit_path is None else Path(audit_path)
    complete, audit = read(prior/'complete.json'), read(audit_path)
    if complete['status'] != 'completed' or not audit['status'].startswith('passed') or audit['audit_mode'] != 'full':
        raise ValueError('Prior formal integration must have a completed full audit')
    if audit['source_complete_sha256'] != sha(prior/'complete.json'):
        raise ValueError('Prior audit is not bound to the endpoint completion record')
    names = [f'rank{rank}/result.json', f'rank{rank}/geometry.json']
    bindings = {}
    for name in names:
        digest = sha(prior/name)
        if digest != complete['files'][name] or digest != audit['output_sha256'][name]:
            raise ValueError('Prior endpoint file identity mismatch: ' + name)
        bindings[name] = digest
    result, geometry = (read(prior/name) for name in names)
    for field, expected in dict(status='completed', rank=rank, design_count=9,
                                sample_count=9, control_variables=1, candidate_levels=9,
                                residual_degrees_of_freedom=9-rank).items():
        if result[field] != expected:
            raise ValueError('Unexpected endpoint geometry field: ' + field)
    critical = tuple(map(F, result['critical_values_exact']))
    if len(critical) != 5 or critical[:4] != (F(0), F(2), F(4), F(8)):
        raise ValueError('Prior endpoint indices must be the predeclared four and eight')
    bounds = result['final_summary']['probability_bounds']
    if len(bounds) != 5:
        raise ValueError('Expected all five original CDF records')
    lower, upper = bounds[2], bounds[3]
    if cdf_decision(lower) != 'below_target' or cdf_decision(upper) != 'at_or_above_target':
        raise ValueError('Prior full CDF intervals do not prove the initial bracket')
    bracket = dict(lower_exact='4', upper_exact='8', lower_cdf_interval=lower,
                   upper_cdf_interval=upper)
    metadata = dict(source_directory=str(prior), source_complete_sha256=sha(prior/'complete.json'),
                    audit_sha256=sha(audit_path), endpoint_file_hashes=bindings,
                    old_endpoint_integrals_repeated=0, old_conservative_constants_recomputed=0)
    return bracket, geometry, metadata


def compact(record):
    return {key: value for key, value in record.items() if key != 'query_records'}


def execute_geometry(rank, directory):
    directory = Path(directory)
    directory.mkdir(exist_ok=False)
    load_start = time.perf_counter()
    initial, previous_geometry, identity = initial_evidence(rank)
    load_seconds = time.perf_counter()-load_start
    geometry = outcome = None
    started_utc = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    try:
        clear_numerical_caches()
        geometry = build_public_geometry(rank)
        if serial(geometry.as_dict()) != previous_geometry:
            raise ValueError('Rebuilt public geometry differs from the audited original')
        prepared = time.perf_counter()-started
        outcome = invert_quantile(geometry, initial, started=started, seconds=SECONDS,
                                  cumulative_leaves=LEAVES)
        record = dict(outcome.record, rank=rank, design_count=9, sample_count=9,
                      residual_degrees_of_freedom=9-rank, control_variables=1,
                      candidate_levels=9, fold_factor=1 if rank == 1 else 2,
                      truncation_radius_exact='6', started_at_utc=started_utc,
                      geometry_preparation_seconds=prepared, initial_evidence=identity,
                      resource_role='deterministic_internal_calibration_not_simulation_budget',
                      simulation_evaluation_budget_used=0, **ZERO_COUNTS)
        # All complete trees are materialized only after the controller has stopped.
        serial_start = time.perf_counter()
        save(directory/'geometry.json', geometry.as_dict())
        if len(outcome.query_objects) != len(record['query_records']):
            raise ValueError('Missing retained query object or explicit failed-root marker')
        for query, frozen in zip(record['query_records'], outcome.query_objects):
            target = directory/'queries'/f"query{query['query_id']:03d}"
            save(target/'record.json', query)
            if frozen is not None:
                save(target/'partition.json', frozen.state())
        save(directory/'result.json', record)
        serialization_seconds = time.perf_counter()-serial_start
        save(directory/'costs.json', dict(
            old_endpoint_loading_and_identity_check_seconds=load_seconds,
            compute_seconds=record['compute_seconds'],
            geometry_preparation_seconds=prepared,
            deferred_state_conversion_and_artifact_writes_seconds=serialization_seconds,
            serialization_excludes_this_cost_file_and_hash_binding=True,
            state_serializations_during_computation=0,
            cost_scope='single execution on the recorded host; no speed generalization'))
        files = {p.relative_to(directory).as_posix(): sha(p)
                 for p in sorted(directory.rglob('*')) if p.is_file()}
        save(directory/'complete.json', dict(status=record['status'], rank=rank,
                                            stop_reason=record['stop_reason'], files=files))
        if record['status'] != 'completed':
            raise ArithmeticError('Numerical failure preserved; remaining formal geometries must not run')
        return compact(record)
    except BaseException as exc:
        failure = dict(status='failed_preserved', rank=rank, exception_type=type(exc).__name__,
                       exception_message=str(exc), traceback=traceback.format_exc(),
                       valid_record_already_saved=(directory/'result.json').exists(),
                       initial_valid_bracket=initial, initial_evidence=identity,
                       partial_record=getattr(exc, 'partial_record', None),
                       no_automatic_replay=True, **ZERO_COUNTS)
        if outcome is not None:
            failure['controller_record'] = outcome.record
        save(directory/'failure.json', failure)
        raise


def _run(output):
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT/'outputs') or output.exists():
        raise ValueError('A fresh directory under outputs is required')
    before = time.perf_counter()
    sources = {name: sha(ROOT/name) for name in SOURCE_NAMES}
    previous = {name: sha(ROOT/name) for name in PRIOR_NAMES}
    evidence = {name: sha(ROOT/name) for name in EVIDENCE_NAMES}
    for name in EVIDENCE_NAMES:
        if not read(ROOT/name)['status'].startswith('passed'):
            raise ValueError('Required pre-execution evidence has not passed: ' + name)
    pre_review = read(ROOT/EVIDENCE_NAMES[2])
    for name in SOURCE_NAMES:
        if pre_review['source_hashes'].get(name) != sources[name]:
            raise ValueError('Unreviewed or changed source: ' + name)
    tested = read(ROOT/EVIDENCE_NAMES[3])
    for name, digest in tested['source_hashes'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Tested source has changed: ' + name)
    source_preparation_seconds = time.perf_counter()-before
    output.mkdir(parents=True, exist_ok=False)
    for name in SOURCE_NAMES:
        destination = output/'source_snapshot'/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write((ROOT/name).read_bytes())
    save(output/'protocol.json', dict(
        study_role='reliable_low_dimensional_95_percent_common_quantile_inversion',
        ranks_in_execution_order=[1,2], formal_executions_per_rank=1,
        seconds_per_geometry_including_preparation=SECONDS,
        cumulative_leaf_limit_per_geometry=LEAVES, critical_width_target_exact='1/100',
        maximum_successful_bisections=9, target_probability_exact='19/20', radius_exact='6',
        initial_bracket_exact=['4','8'], fold_factors_by_rank={'1':1,'2':2},
        source_hashes=sources, previous_artifact_hashes=previous,
        pre_execution_evidence_hashes=evidence,
        source_and_pre_evidence_validation_seconds=source_preparation_seconds,
        resource_role='internal_numerical_work_and_time_caps_not_simulation_evaluation_budget',
        simulation_evaluation_budget_used=0, previous_integrals_repeated=0,
        new_reference_integrals=0, python=sys.version, platform=platform.platform(),
        processor=platform.processor(), **ZERO_COUNTS))
    started = time.perf_counter()
    rows = []
    with (output/'events.jsonl').open('x', encoding='utf-8') as stream:
        def emit(event):
            stream.write(json.dumps(event, ensure_ascii=False, allow_nan=False)+'\n')
            stream.flush()
            os.fsync(stream.fileno())
        for rank in (1,2):
            emit(dict(event='geometry_started', rank=rank, utc=datetime.now(timezone.utc).isoformat()))
            try:
                row = execute_geometry(rank, output/f'rank{rank}')
            except BaseException as exc:
                emit(dict(event='geometry_failed', rank=rank, error=repr(exc)))
                raise
            rows.append(row)
            event = {key: row[key] for key in ('rank','stop_reason','compute_seconds',
                     'critical_bracket_width_exact','critical_precision_met','cumulative_leaf_count','query_count')}
            emit(dict(event='geometry_completed', **event))
            print(json.dumps(event, ensure_ascii=False), flush=True)
    for name, digest in {**sources, **previous, **evidence}.items():
        if sha(ROOT/name) != digest:
            raise ValueError('Source or evidence changed during formal study: ' + name)
    save(output/'summary.json', dict(status='completed', geometries=rows,
         formal_geometry_executions=2,
         wall_seconds_through_two_geometry_serializations=time.perf_counter()-started,
         simulation_evaluation_budget_used=0,
         no_claim_of_high_dimensional_or_performance_success=True, **ZERO_COUNTS))
    files = {p.relative_to(output).as_posix(): sha(p)
             for p in sorted(output.rglob('*')) if p.is_file()}
    save(output/'complete.json', dict(status='completed', files=files,
                                     formal_geometry_executions=2, **ZERO_COUNTS))
    return rows


def run(output=DEFAULT_OUTPUT):
    output = Path(output).resolve()
    existed_before = output.exists()
    try:
        return _run(output)
    except BaseException as exc:
        if not existed_before and output.is_relative_to(ROOT/'outputs') and output.exists():
            save(output/'failure.json', dict(status='failed_preserved', exception_type=type(exc).__name__,
                 exception_message=str(exc), traceback=traceback.format_exc(),
                 no_automatic_replay=True, **ZERO_COUNTS))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    run(parser.parse_args().output)
