"""Two fixed public geometries for deterministic simultaneous quantile integration.

No observations, estimators, portfolios, random streams, or real-domain calibration.
All five CDF requests share one partition and one wall-clock budget per geometry.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

from .directional_quantile_numeric import (
    SharedCDFPartition, build_public_geometry, conservative_constant, clear_numerical_caches,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / 'outputs/directional_quantile_feasibility'
SECONDS = 120.0
LEAVES = 65536
WIDTH = F(1, 10000)
TAIL = F(1, 1000000)
RADIUS = F(6)
ZERO_COUNTS = {
    'new_scalar_responses': 0, 'old_response_values_parsed': 0,
    'new_statistical_fits': 0, 'new_recommendations': 0,
    'new_performance_evaluations': 0, 'real_domain_calibrations': 0,
    'random_generator_calls': 0,
}
SOURCE_NAMES = (
    'research_v3/run_directional_quantile_numeric.py',
    'research_v3/directional_quantile_numeric.py',
    'research_v3/certified_numeric.py',
    'reviews/directional_quantile_protocol.md',
    'reviews/directional_quantile_theory_contract.md',
    'reviews/directional_quantile_audit_design_review.md',
)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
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
        raise FileExistsError('Refusing to overwrite ' + str(path))
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('x', encoding='utf-8') as handle:
        json.dump(serial(record), handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def stopping_reason(summary, elapsed, *, seconds=SECONDS, leaves=LEAVES):
    """Priority is scientific precision, leaf limit, then wall-clock limit."""
    bounds = [[F(v) for v in b] for b in summary['inside_probability_bounds']]
    if len(bounds) != 5 or any(not F(0) <= lo <= hi <= F(1) for lo, hi in bounds):
        raise ValueError('Expected five ordered subprobability enclosures')
    if not 0 <= F(summary['tail_mass_upper_exact']) <= 1:
        raise ValueError('Invalid tail probability enclosure')
    if all(hi - lo <= WIDTH for lo, hi in bounds) and F(summary['tail_mass_upper_exact']) <= TAIL:
        return 'precision_target_met'
    if summary['leaf_count'] >= leaves:
        return 'leaf_budget_exhausted'
    if elapsed >= seconds:
        return 'time_budget_exhausted'
    return None


def refine_shared(partition, started, *, clock=time.perf_counter,
                  seconds=SECONDS, leaves=LEAVES):
    """Retain complete atomic splits; never start another split after the deadline."""
    trace = []
    initial = partition.summary()
    while True:
        summary = partition.summary()
        elapsed = clock() - started
        reason = stopping_reason(summary, elapsed, seconds=seconds, leaves=leaves)
        if reason:
            return {
                'stop_reason': reason, 'initial_summary': initial,
                'final_summary': summary, 'compute_seconds': elapsed,
                'deadline_overrun_seconds': max(0.0, elapsed - seconds),
                'splits_started_before_deadline_and_finished_after': sum(
                    t['before_seconds'] < seconds <= t['after_seconds'] for t in trace),
                'timed_split_trace': trace,
            }
        if summary['leaf_count'] < 1 or summary['leaf_count'] + 1 > leaves:
            raise ValueError('Invalid leaf count before an atomic split')
        before = clock() - started
        # The resource check occurs immediately before step, not only above.
        if before >= seconds:
            continue
        split = partition.step()
        after = clock() - started
        updated = partition.summary()
        if updated['leaf_count'] != summary['leaf_count'] + 1:
            raise ValueError('A binary split must increase live leaves by exactly one')
        trace.append({
            'before_seconds': before, 'after_seconds': after,
            'atomic_step_seconds': after - before,
            'split': split,
            'leaf_count_after': updated['leaf_count'],
            'inside_probability_bounds_after': updated['inside_probability_bounds'],
            'maximum_inside_width_exact_after': updated['maximum_inside_width_exact'],
        })


def execute_geometry(rank, directory):
    directory.mkdir(exist_ok=False)
    geometry = baseline = partition = None
    started_utc = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    try:
        clear_numerical_caches()
        geometry = build_public_geometry(rank)
        if time.perf_counter() - started >= SECONDS:
            raise TimeoutError('Preparation budget exhausted after public geometry; no baseline or partition started')
        baseline = conservative_constant(geometry)
        if time.perf_counter() - started >= SECONDS:
            raise TimeoutError('Preparation budget exhausted after conservative constant; no partition started')
        c_values = tuple(map(F, baseline['critical_values_exact']))
        if c_values[:4] != (F(0), F(2), F(4), F(8)) or len(c_values) != 5:
            raise ValueError('Predeclared CDF requests changed')
        partition = SharedCDFPartition(geometry, c_values, radius=RADIUS)
        prepared = time.perf_counter() - started
        run = refine_shared(partition, started)
        # state serialization is outside the computation resource allowance.
        serialize_started = time.perf_counter()
        full_state = partition.state()
        save(directory / 'geometry.json', geometry.as_dict())
        save(directory / 'baseline.json', baseline)
        save(directory / 'partition.json', full_state)
        result = {
            'status': 'completed', 'rank': rank, 'design_count': 9,
            'sample_count': 9, 'residual_degrees_of_freedom': 9 - rank,
            'critical_values_exact': c_values,
            'started_at_utc': started_utc,
            'shared_seconds_limit': SECONDS, 'live_leaf_limit': LEAVES,
            'truncation_radius_exact': str(RADIUS),
            'inside_width_target_exact': str(WIDTH), 'tail_target_exact': str(TAIL),
            'geometry_baseline_and_partition_initialization_seconds': prepared,
            **run, **ZERO_COUNTS,
        }
        save(directory / 'result.json', result)
        serialize_seconds = time.perf_counter() - serialize_started
        save(directory / 'costs.json', {
            'compute_seconds': run['compute_seconds'],
            'state_conversion_and_four_artifact_writes_seconds': serialize_seconds,
            'geometry_baseline_and_partition_initialization_seconds': prepared,
            'serialization_excludes_this_cost_file_and_hash_binding': True,
        })
        bindings = {p.name: sha(p) for p in sorted(directory.glob('*.json'))}
        save(directory / 'complete.json', {
            'status': 'completed', 'rank': rank,
            'stop_reason': run['stop_reason'], 'files': bindings,
        })
        return {
            k: v for k, v in result.items() if k not in ('timed_split_trace', 'initial_summary')
        }
    except BaseException as exc:
        error = {
            'status': 'failed_preserved', 'rank': rank,
            'compute_seconds_until_exception': time.perf_counter() - started,
            'exception_type': type(exc).__name__, 'exception_message': str(exc),
            'traceback': traceback.format_exc(), **ZERO_COUNTS,
        }
        if hasattr(exc, 'partial_record'):
            error['partial_numeric_record'] = serial(exc.partial_record)
        for name, value in (('geometry', geometry.as_dict() if geometry is not None else None),
                            ('baseline', baseline)):
            if value is not None:
                try:
                    save(directory / ('failed_' + name + '.json'), value)
                except BaseException as snapshot_exc:
                    error[name + '_snapshot_error'] = repr(snapshot_exc)
        if partition is not None:
            try:
                save(directory / 'failed_partition.json', partition.state())
            except BaseException as snapshot_exc:
                error['partition_snapshot_error'] = repr(snapshot_exc)
        save(directory / 'failure.json', error)
        raise


def _run(output=DEFAULT_OUTPUT):
    output = Path(output).resolve()
    allowed = ROOT / 'outputs'
    if not output.is_relative_to(allowed) or output == allowed:
        raise ValueError('Use a new study directory under the research outputs directory')
    if output.exists():
        raise FileExistsError('Formal study identities cannot be replayed or overwritten')
    evidence_names = (
        'audit/directional_quantile_preservation_precheck.json',
        'reviews/directional_quantile_theory_contract_check.json',
        'reviews/directional_quantile_pre_execution_review.json',
        'audit/directional_quantile_pytest_result.json',
    )
    evidence = {}
    for name in evidence_names:
        record = json.loads((ROOT / name).read_text(encoding='utf-8'))
        if not str(record.get('status', '')).startswith('passed'):
            raise ValueError('Incomplete pre-execution evidence: ' + name)
        evidence[name] = sha(ROOT / name)
    sources = {name: sha(ROOT / name) for name in SOURCE_NAMES}
    pre_review = json.loads((ROOT / evidence_names[2]).read_text(encoding='utf-8'))
    for name, digest in pre_review['source_hashes'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('Reviewed implementation changed: ' + name)
    output.mkdir(parents=True, exist_ok=False)
    for name in SOURCE_NAMES:
        dest = output / 'source_snapshot' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as handle:
            handle.write((ROOT / name).read_bytes())
    save(output / 'protocol.json', {
        'study_role': 'deterministic_public_low_dimensional_numerical_feasibility',
        'ranks_in_execution_order': [1, 2], 'formal_executions_per_rank': 1,
        'five_c_values_share_partition_and_geometry_seconds_limit': True,
        'seconds_per_geometry_including_preparation': SECONDS,
        'max_live_leaves_per_geometry': LEAVES,
        'radius_exact': str(RADIUS), 'inside_width_target_exact': str(WIDTH),
        'tail_target_exact': str(TAIL), 'fixed_c_prefix_exact': ['0', '2', '4', '8'],
        'source_hashes': sources, 'pre_execution_evidence_hashes': evidence,
        'python': sys.version, **ZERO_COUNTS,
    })
    started = time.perf_counter()
    rows = []
    journal = output / 'events.jsonl'
    with journal.open('x', encoding='utf-8') as handle:
        for rank in (1, 2):
            def emit(record):
                handle.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + '\n')
                handle.flush()
                os.fsync(handle.fileno())
            emit({'event': 'geometry_started', 'rank': rank, 'utc': datetime.now(timezone.utc).isoformat()})
            try:
                row = execute_geometry(rank, output / ('rank' + str(rank)))
            except BaseException as exc:
                emit({'event': 'geometry_failed', 'rank': rank, 'error': repr(exc)})
                raise
            rows.append(row)
            emit({'event': 'geometry_completed', 'rank': rank,
                  'stop_reason': row['stop_reason'], 'compute_seconds': row['compute_seconds']})
            print(json.dumps({'rank': rank, 'stop_reason': row['stop_reason'],
                              'compute_seconds': row['compute_seconds'],
                              'leaf_count': row['final_summary']['leaf_count'],
                              'maximum_inside_width_exact': row['final_summary']['maximum_inside_width_exact']},
                             ensure_ascii=False), flush=True)
    for name, digest in sources.items():
        if sha(ROOT / name) != digest:
            raise ValueError('Source changed while computing: ' + name)
    save(output / 'summary.json', {
        'status': 'completed', 'geometries': rows,
        'formal_geometry_executions': 2,
        'wall_seconds_through_two_geometry_serializations': time.perf_counter() - started,
        'no_claim_of_high_dimensional_or_performance_success': True,
        **ZERO_COUNTS,
    })
    files = {p.relative_to(output).as_posix(): sha(p)
             for p in sorted(output.rglob('*')) if p.is_file()}
    save(output / 'complete.json', {'status': 'completed', 'files': files,
                                  'formal_geometry_executions': 2, **ZERO_COUNTS})
    return rows


def run(output=DEFAULT_OUTPUT):
    """Preserve a top-level failure without modifying an existing study directory."""
    output = Path(output).resolve()
    existed_before = output.exists()
    try:
        return _run(output)
    except BaseException as exc:
        if not existed_before and output.is_relative_to(ROOT / 'outputs') and output.exists():
            save(output / 'failure.json', {
                'status': 'failed_preserved', 'exception_type': type(exc).__name__,
                'exception_message': str(exc), 'traceback': traceback.format_exc(),
                'no_automatic_replay': True, **ZERO_COUNTS,
            })
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    run(args.output)


if __name__ == '__main__':
    main()
