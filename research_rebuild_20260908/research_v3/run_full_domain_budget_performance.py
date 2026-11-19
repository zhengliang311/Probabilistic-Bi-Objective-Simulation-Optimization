"""Fixed-design paired experiment with fresh, once-only shared-key responses.

Internal execution provenance stays outside the scientific manuscript.
prepare never creates a random generator; only execute-world draws responses.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import json
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
import scipy

from .regression_information import RegressionStatistics, prepare_design, load_prepared_design
from .full_domain_lr_information import recommend_from_snapshot
from .full_domain_lr_calibration import critical_values
from .run_regression_information import sha, load, save, event, serial
from .run_regression_lr import public_model, evaluate
from .full_domain_budget_performance import SharedResponseCache, METHODS, VIEWS, BUDGETS, NAMESPACE, summarize_results

ROOT = Path(__file__).resolve().parents[1]
REPLICATIONS = 64
WORLD_COUNT = 3
BODY_SECONDS = 14400
TOLERANCE = F(1, 10**8)
QUANTUM = F(1, 10**12)
MAX_EVALUATIONS = 12
AUDITOR = 'reviews/audit_full_domain_budget.py'
PREVIOUS = 'outputs/sampling_design_performance'
PRESERVATION = 'audit/full_domain_budget_preservation_precheck.json'
SOURCES = (
    'research_v3/full_domain_budget_performance.py','research_v3/run_full_domain_budget_performance.py',
    'research_v3/full_domain_lr_calibration.py','research_v3/full_domain_lr_information.py',
    'research_v3/regression_information.py','research_v3/regression_lr_information.py',
    'research_v3/regression_lr_distribution.py','research_v3/regression_distributions.py',
    'research_v3/budget_distributions.py','research_v3/certified_numeric.py','research_v3/budget_hypervolume.py',
    'research_v3/run_regression_information.py','research_v3/run_regression_lr.py',
    'research_v3/tests/test_full_domain_budget_performance.py',
    'research_v3/tests/test_full_domain_budget_performance_runner.py',
    'research_v3/tests/test_full_domain_lr_calibration.py','research_v3/tests/test_full_domain_lr_information.py',
    'reviews/full_domain_budget_protocol.md','reviews/full_domain_budget_theory_contract.md',
    'reviews/acceptance_gap_next_study_candidate.md', AUDITOR,
    'reviews/audit_sampling_design_performance.py','reviews/audit_regression_lr_output.py',
    'reviews/audit_regression_information_output.py','reviews/audit_medium_budget_pre_execution.py',
)


def within_root(path):
    path = Path(path).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('Study outputs must remain inside the research directory')
    return path


def check_hashes(directory, hashes):
    for name, digest in hashes.items():
        path = (Path(directory)/name).resolve()
        if not path.is_relative_to(Path(directory).resolve()) or sha(path) != digest:
            raise ValueError('Source or input changed: '+name)


def prepare(output):
    output = within_root(output)
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True, exist_ok=False)
    tick = time.monotonic()
    try:
        return _prepare(output)
    except BaseException as exc:
        save(output/'preparation_failure.json', {'status':'failed','exception_type':type(exc).__name__,
            'exception':str(exc),'elapsed_seconds':time.monotonic()-tick,'new_scalar_calls':0,
            'calibration_progress':getattr(exc,'calibration_progress',None),
            'available_source_hashes':{n:sha(ROOT/n) for n in SOURCES if (ROOT/n).is_file()},
            'policy':'Preserve failed preparation and cost; no new observations or automatic retry.'})
        raise


def _prepare(output):
    tick = time.monotonic()
    preservation = load(ROOT/PRESERVATION)
    if preservation['status'] != 'passed':
        raise ValueError('Historical preservation check must pass')
    names = (PRESERVATION,'audit/acceptance_gap_delivery_validation.json',
        PREVIOUS+'/ready.json',PREVIOUS+'/public_model.json',PREVIOUS+'/orders.json',
        PREVIOUS+'/prepared_designs.json',PREVIOUS+'/calibration.json',
        PREVIOUS+'/evaluation_inputs/geometry.json','reviews/sampling_design_performance_output_independent_audit.json')
    pins = {name:sha(ROOT/name) for name in names}
    previous_ready = load(ROOT/PREVIOUS/'ready.json')
    check_hashes(ROOT/PREVIOUS,previous_ready['input_hashes'])
    check_hashes(ROOT,previous_ready['new_source_hashes'])
    check_hashes(ROOT/PREVIOUS/'source_snapshot',previous_ready['new_source_hashes'])
    if load(ROOT/names[-1])['status'] != 'passed':
        raise ValueError('Previous performance independent audit must have passed')
    record = load(ROOT/PREVIOUS/'public_model.json')
    public = public_model(record)
    orders = load(ROOT/PREVIOUS/'orders.json') | {'full_domain':list(range(3125))}
    if len(public.features)!=3125 or len(set(public.features))!=3125:
        raise ValueError('Require unchanged full five-dimensional domain')
    old_prepared = load(ROOT/PREVIOUS/'prepared_designs.json')
    prepared = {m:{} for m in METHODS}
    for method,n in VIEWS:
        if len(orders[method])!=n or len(set(orders[method]))!=n:
            raise ValueError('Require declared distinct fixed design keys')
        design = prepare_design(public,orders[method])
        rec = design.as_dict()
        if method != 'full_domain' and rec != old_prepared[method][str(n)]:
            raise ValueError('An existing N960 prepared design changed')
        prepared[method][str(n)] = rec
    overlap = len(set(orders[METHODS[0]]) & set(orders[METHODS[1]]))
    if overlap != 293:
        raise ValueError('Unexpected N960 paired overlap')
    calibration_tick = time.monotonic()
    calibration = {'960':critical_values(960,reused_record=load(ROOT/PREVIOUS/'calibration.json')['960']),
                   '3125':critical_values(3125)}
    calibration_seconds = time.monotonic()-calibration_tick
    source_hashes = {}
    for name in SOURCES:
        destination = output/'source_snapshot'/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, destination)
        source_hashes[name] = sha(destination)
        if source_hashes[name] != sha(ROOT/name):
            raise ValueError('Source changed during preparation')
    save(output/'public_model.json', record)
    save(output/'orders.json', orders)
    save(output/'prepared_designs.json', prepared)
    save(output/'calibration.json',calibration)
    (output/'evaluation_inputs').mkdir()
    shutil.copyfile(ROOT/PREVIOUS/'evaluation_inputs/geometry.json', output/'evaluation_inputs/geometry.json')
    protocol = {'world_count': WORLD_COUNT, 'replications_per_world': REPLICATIONS,
        'methods': METHODS, 'views':VIEWS, 'budgets': BUDGETS, 'new_stream_namespace': NAMESPACE,
        'bit_generator': 'PCG64', 'normal_call': 'one scalar standard_normal per ascending union key',
        'maximum_union_size': 3125, 'N960_overlap': overlap,
        'new_scalar_responses': 600000, 'unique_method_key_reads': 968640,
        'view_response_reads': 968640, 'repeated_budget_view_reads': 0,
        'new_statistics_updates': 968640, 'new_recommendations': 576,
        'compute_processes': 3, 'per_world_body_seconds_limit': BODY_SECONDS,
        'optimization_tolerance_exact': TOLERANCE, 'risk_quantum_exact': QUANTUM,
        'max_evaluations_per_design': MAX_EVALUATIONS,
        'primary_rho': '9/10', 'primary_tests': 6, 'test': 'two-sided exact conditional McNemar',
        'multiplicity': 'Holm', 'family_error_exact': '1/20',
        'secondary_rhos': ['1/2','4/5','1'], 'new_independent_confirmation_samples': 0,
        'reservation_policy': 'entire pair union durably reserved before its first draw; reservation is not a call',
        'failure_policy': 'preserve and stop; no identity replacement or automatic retry',
        'numpy_version': np.__version__, 'scipy_version': scipy.__version__, 'python_version': sys.version,
        'scope': 'fresh noise on a previously developed fixed panel; not broad external confirmation'}
    save(output/'protocol.json', protocol)
    names = ('public_model.json','orders.json','prepared_designs.json','calibration.json',
             'evaluation_inputs/geometry.json','protocol.json')
    ready = {'status': 'prepared', 'timestamp_ns': time.time_ns(), 'new_source_hashes': source_hashes,
        'predecessor_hashes': pins, 'input_hashes': {n: sha(output/n) for n in names},
        'preparation_seconds': time.monotonic()-tick, 'calibration_seconds':calibration_seconds, 'new_scalar_calls': 0,
        'old_response_values_parsed': 0, 'old_statistics_imported': 0, 'old_recommendations_imported': 0}
    save(output/'ready.json', ready)
    return {'status': 'prepared', 'output': str(output), 'new_scalar_calls': 0,
            'preparation_seconds': ready['preparation_seconds']}


def authenticate(output, pre_audit=None):
    output = within_root(output)
    ready = load(output/'ready.json')
    check_hashes(ROOT, ready['predecessor_hashes'])
    check_hashes(ROOT, ready['new_source_hashes'])
    check_hashes(output/'source_snapshot', ready['new_source_hashes'])
    check_hashes(output, ready['input_hashes'])
    if pre_audit is not None:
        report = load(pre_audit)
        if (report['status'] != 'passed' or report['prepared_ready_sha256'] != sha(output/'ready.json')
                or report['audit_source_sha256'] != sha(ROOT/AUDITOR)
                or report['prepared_input_hashes'] != ready['input_hashes']):
            raise ValueError('Require the current independent prepared-input audit')
    return ready


def snapshot_record(snapshot):
    def pair(value):
        return [str(value.lo), str(value.hi)]
    return {'coefficient_estimate_intervals': [pair(x) for x in snapshot['coefficient_intervals']],
        'sse_interval': pair(snapshot['sse']), 'sse_natural_interval': pair(snapshot['sse_natural']),
        'sse_nonnegative_intersection_applied': snapshot['sse_nonnegative_intersection_applied']}


def body_guard(start):
    if time.monotonic()-start > BODY_SECONDS:
        raise TimeoutError('Prespecified per-world execution-body limit exceeded; preserve without replay')


def run_pair(output, shard, world, replication, public, orders, designs, calibration, journal, start):
    """The learner calls below receive only its own current prefix and public data."""
    body_guard(start)
    cache = SharedResponseCache(public.features, public.scales, orders, world, replication)
    if cache.normal_source != 'numpy_generator_standard_normal':
        raise ValueError('Formal execution cannot use an injected test random source')
    identity = {'world_index': world, 'replication': replication}
    stem = f'rep{replication:02d}'
    raw_path = shard/'raw'/f'{stem}.jsonl'
    reservation_path = shard/'reservation'/f'{stem}.json'
    reservation = identity | {'seed_entropy': list(cache.seed_entropy), 'stream_id': cache.stream_id,
        'union_keys': cache.union_keys, 'reserved_count': len(cache.union_keys), 'actual_draws_at_reservation': 0,
        'scalar_call_rule': 'ordinal 1..len(union_keys) in ascending key order', 'timestamp_ns': time.time_ns()}
    save(reservation_path, reservation)
    event(journal, identity | {'event': 'raw_reserved', 'path': reservation_path.relative_to(shard).as_posix(),
                              'sha256': sha(reservation_path), 'reserved_count': len(cache.union_keys)})
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    last_record = None
    try:
        with raw_path.open('x', encoding='utf-8') as raw:
            while not cache.complete:
                body_guard(start)
                last_record = cache.draw_next()
                raw.write(json.dumps(last_record, ensure_ascii=False, allow_nan=False)+'\n')
                raw.flush()
            os.fsync(raw.fileno())
        raw_digest = sha(raw_path)
        event(journal, identity | {'event': 'raw_saved', 'path': raw_path.relative_to(shard).as_posix(),
                                  'sha256': raw_digest, 'count': cache.counts()['new_scalar_responses']})
        saved = []
        stats_updates = 0
        for method,n in VIEWS:
            statistics = RegressionStatistics(public)
            body_guard(start)
            design = designs[method][n]
            view = cache.prefix_view(method, n)
            if tuple(k for k, _ in view) != design.sampling_keys:
                raise ValueError('Learner prefix differs from the fixed public design')
            previous_size = len(statistics.keys)
            for key, response in view[previous_size:]:
                statistics.observe(key, response)
                stats_updates += 1
            snapshot = statistics.snapshot(design)
            stat_path = shard/'statistics'/f'{stem}_{method}_n{n}.json'
            metadata = identity | {'method': method, 'budget': n, 'public_identity': public.public_identity,
                'raw_path': raw_path.relative_to(shard).as_posix(), 'raw_sha256': raw_digest,
                'prepared_identity': design.as_dict()['prepared_identity']}
            save(stat_path, metadata | snapshot_record(snapshot) | {
                'new_statistics_updates': n-previous_size, 'cumulative_statistics_updates': n})
            stat_digest = sha(stat_path)
            event(journal, metadata | {'event': 'statistics_saved', 'path': stat_path.relative_to(shard).as_posix(),
                'sha256': stat_digest, 'new_statistics_updates': n-previous_size})
            tick = time.monotonic()
            rec = recommend_from_snapshot(public, snapshot, design, calibration[str(n)],
                optimization_tolerance=TOLERANCE, max_evaluations_per_design=MAX_EVALUATIONS, quantum=QUANTUM)
            elapsed = time.monotonic()-tick
            rec_path = shard/'recommendations'/f'{stem}_{method}_n{n}.json'
            rec = rec | metadata | {'inference_seconds': elapsed,
                'statistics_path': stat_path.relative_to(shard).as_posix(), 'statistics_sha256': stat_digest}
            save(rec_path, rec)
            item = identity | {'method': method, 'budget': n, 'inference_seconds': elapsed,
                'recommendation_path': rec_path.relative_to(shard).as_posix(), 'recommendation_sha256': sha(rec_path),
                'statistics_path': stat_path.relative_to(shard).as_posix(), 'statistics_sha256': stat_digest}
            event(journal, item | {'event': 'recommendation_saved'})
            saved.append(item)
            body_guard(start)
        event(journal, identity | {'event': 'all_three_recommendations_saved', 'recommendations': saved,
            'cache_counts': cache.counts(), 'new_statistics_updates': stats_updates})
        # Analytic truth is first loaded here, after all three persisted decisions.
        truth = load(output/'evaluation_inputs/geometry.json')['worlds'][world]
        tick = time.monotonic()
        rows = []
        for item in saved:
            rec = load(shard/item['recommendation_path'])
            rows.append(item | evaluate(public, rec, truth) | {
                'nonconverged_design_count': rec['nonconverged_design_count'],
                'missing_finite_lower_count': rec['missing_finite_lower_count'],
                'reliable_point_evaluations': sum(rec['evaluations_per_design']),
                'complete_risk_grid_design_count': len(rec['upper_risk_grid'])})
        evaluation_seconds = time.monotonic()-tick
        evaluation_path = shard/'evaluations'/f'{stem}.json'
        save(evaluation_path, rows)
        event(journal, identity | {'event': 'evaluation_saved', 'path': evaluation_path.relative_to(shard).as_posix(),
            'sha256': sha(evaluation_path), 'rows': len(rows), 'evaluation_seconds': evaluation_seconds})
        counts = cache.counts() | {'new_statistics_updates': stats_updates, 'new_recommendations': len(rows),
                                  'evaluation_seconds': evaluation_seconds}
        event(journal, identity | {'event': 'replication_completed', 'counts': counts, 'timestamp_ns': time.time_ns()})
        body_guard(start)
        return rows, counts
    except BaseException as exc:
        failure = identity | {'status': 'failed', 'exception_type': type(exc).__name__, 'exception': str(exc),
            'cache_counts': cache.counts(), 'last_returned_record': last_record,
            'raw_path': raw_path.relative_to(shard).as_posix(), 'timestamp_ns': time.time_ns(),
            'policy': 'Preserve this identity and every attempted call; no replay or replacement.'}
        save(shard/'pair_failures'/f'{stem}.json', failure)
        raise


def execute_world(output, world, pre_audit):
    output = within_root(output)
    if type(world) is not int or not 0 <= world < WORLD_COUNT:
        raise ValueError('Invalid world index')
    ready = authenticate(output, pre_audit)
    protocol = load(output/'protocol.json')
    if (protocol['numpy_version'] != np.__version__ or protocol['scipy_version'] != scipy.__version__
            or protocol['python_version'] != sys.version or protocol['per_world_body_seconds_limit'] != BODY_SECONDS):
        raise ValueError('Execution environment differs from preparation')
    shard = output/'worlds'/f'world{world}'
    shard.mkdir(parents=True, exist_ok=False)
    started_ns = time.time_ns()
    start = time.monotonic()
    rows, pair_counts = [], []
    context = {'world_index': world}
    try:
        save(shard/'started.json', {'world_index': world, 'timestamp_ns': started_ns,
            'ready_sha256': sha(output/'ready.json'), 'pre_audit_sha256': sha(pre_audit),
            'audit_source_sha256': sha(ROOT/AUDITOR)})
        public = public_model(load(output/'public_model.json'))
        orders = load(output/'orders.json')
        prepared = load(output/'prepared_designs.json')
        designs = {m:{n:load_prepared_design(public,prepared[m][str(n)])} for m,n in VIEWS}
        calibration = load(output/'calibration.json')
        with (shard/'events.jsonl').open('x', encoding='utf-8') as journal:
            for replication in range(REPLICATIONS):
                context = {'world_index': world, 'replication': replication}
                new_rows, counts = run_pair(output, shard, world, replication, public, orders, designs, calibration, journal, start)
                rows.extend(new_rows)
                pair_counts.append(context | counts)
                print(json.dumps({'world_index': world, 'replications_completed': replication+1,
                    'new_scalar_responses': sum(c['new_scalar_responses'] for c in pair_counts),
                    'body_seconds': time.monotonic()-start}), flush=True)
        summary = {'status': 'completed', 'world_index': world, 'replications_completed': len(pair_counts),
            'new_recommendations': len(rows), 'new_scalar_responses': sum(c['new_scalar_responses'] for c in pair_counts),
            'pair_counts': pair_counts, 'body_seconds': time.monotonic()-start,
            'started_timestamp_ns': started_ns, 'finished_timestamp_ns': time.time_ns(),
            'inference_seconds_sum': sum(r['inference_seconds'] for r in rows),
            'ready_sha256': sha(output/'ready.json'), 'pre_audit_sha256': sha(pre_audit)}
        save(shard/'results.json', rows)
        save(shard/'summary.json', summary)
        save(shard/'complete.json', {'status': 'completed', 'world_index': world,
            'results_sha256': sha(shard/'results.json'), 'summary_sha256': sha(shard/'summary.json'),
            'events_sha256': sha(shard/'events.jsonl'), 'ready_sha256': sha(output/'ready.json')})
        return {k:v for k,v in summary.items() if k != 'pair_counts'}
    except BaseException as exc:
        save(shard/'failure.json', context | {'status': 'failed', 'exception_type': type(exc).__name__,
            'exception': str(exc), 'completed_replications': len(pair_counts),
            'completed_pair_counts': pair_counts, 'body_seconds': time.monotonic()-start,
            'policy': 'No automatic replay; do not report complete-case results as a complete study.'})
        raise


def collect(output):
    output = within_root(output)
    authenticate(output)
    if (output/'complete.json').exists():
        raise FileExistsError('Study already collected')
    rows, worlds, bound = [], [], {}
    for w in range(WORLD_COUNT):
        shard = output/'worlds'/f'world{w}'
        completion = load(shard/'complete.json')
        if ((shard/'failure.json').exists() or completion['status'] != 'completed'
                or completion['world_index'] != w or completion['ready_sha256'] != sha(output/'ready.json')):
            raise ValueError('World is incomplete or belongs to another study')
        for stem in ('results','summary','events'):
            path = shard/(stem+('.jsonl' if stem == 'events' else '.json'))
            if sha(path) != completion[stem+'_sha256']:
                raise ValueError('Completed world changed')
            bound[path.relative_to(output).as_posix()] = sha(path)
        current = load(shard/'results.json')
        summary = load(shard/'summary.json')
        expected = {(w,r,n,m) for r in range(REPLICATIONS) for m,n in VIEWS}
        if (len(current) != len(expected) or {(r['world_index'],r['replication'],r['budget'],r['method']) for r in current} != expected
                or summary['replications_completed'] != REPLICATIONS or summary['new_scalar_responses'] != 3125*REPLICATIONS):
            raise ValueError('Missing or duplicate fixed world identities or response counts')
        for row in current:
            for kind in ('recommendation','statistics'):
                path = (shard/row[kind+'_path']).resolve()
                if not path.is_relative_to(shard) or sha(path) != row[kind+'_sha256']:
                    raise ValueError('Saved learner artifact changed')
            rows.append(row | {'world_directory': shard.relative_to(output).as_posix()})
        worlds.append(summary)
    summary = summarize_results(rows)
    summary.update({'status': 'completed', 'new_scalar_responses': sum(w['new_scalar_responses'] for w in worlds),
        'new_statistics_updates': sum(c['new_statistics_updates'] for w in worlds for c in w['pair_counts']),
        'view_response_reads': sum(c['view_response_reads'] for w in worlds for c in w['pair_counts']),
        'unique_method_key_reads': sum(c['unique_method_key_reads'] for w in worlds for c in w['pair_counts']),
        'repeated_budget_view_reads': sum(c['repeated_budget_view_reads'] for w in worlds for c in w['pair_counts']),
        'new_recommendations': len(rows), 'new_independent_confirmation_samples': 0,
        'world_body_seconds': [w['body_seconds'] for w in worlds],
        'observed_execution_span_seconds': (max(w['finished_timestamp_ns'] for w in worlds)-min(w['started_timestamp_ns'] for w in worlds))/1e9,
        'inference_seconds_sum': sum(w['inference_seconds_sum'] for w in worlds),
        'timing_note': 'Per-world bodies and inference durations overlap across processes; their sum is not elapsed wall time.'})
    for key, expected in {'new_scalar_responses':600000,'new_statistics_updates':968640,
                          'view_response_reads':968640,'unique_method_key_reads':968640,
                          'repeated_budget_view_reads':0,'new_recommendations':576}.items():
        if summary[key] != expected:
            raise ValueError('Completed total does not match the declared study: '+key)
    save(output/'results.json', rows)
    save(output/'summary.json', summary)
    save(output/'complete.json', {'status':'completed', 'ready_sha256':sha(output/'ready.json'),
        'results_sha256':sha(output/'results.json'),'summary_sha256':sha(output/'summary.json'),
        'world_artifact_hashes':bound,'timestamp_ns':time.time_ns()})
    return {'status':'completed','new_recommendations':len(rows),'new_scalar_responses':summary['new_scalar_responses']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('prepare','execute-world','collect'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--world-index', type=int)
    parser.add_argument('--pre-audit', type=Path)
    args = parser.parse_args()
    if args.mode == 'prepare':
        result = prepare(args.output)
    elif args.mode == 'execute-world':
        if args.pre_audit is None:
            parser.error('--pre-audit is required before any new draw')
        result = execute_world(args.output, args.world_index, args.pre_audit)
    else:
        result = collect(args.output)
    print(json.dumps(serial(result), ensure_ascii=False, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
