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
from .regression_lr_information import recommend_from_snapshot
from .run_regression_information import sha, load, save, event, serial
from .run_regression_lr import public_model, evaluate
from .sampling_design_performance import SharedResponseCache, METHODS, BUDGETS, NAMESPACE, summarize_results

ROOT = Path(__file__).resolve().parents[1]
REPLICATIONS = 64
WORLD_COUNT = 3
BODY_SECONDS = 14400
TOLERANCE = F(1, 10**8)
QUANTUM = F(1, 10**12)
MAX_EVALUATIONS = 12
AUDITOR = 'reviews/audit_sampling_design_performance.py'
PREVIOUS = 'outputs/sampling_design_information'
LR = 'outputs/regression_joint_likelihood_serial'
PINS = {
    'audit/sampling_design_delivery_validation.json': 'fa96c56a0b13d9220b77cd0a53e1bf0fc03b02e2f9fa65412280080d0ca3d4b7',
    PREVIOUS+'/selected_order.json': '2c29ea5014fe9a50b80a1b8e69d0f485d41d8317f73b903312b81c8f34015178',
    PREVIOUS+'/public_inputs.json': '49dccc7f40d3f6bc5a58d067fb42a807cbbc92cc964c71b42579792c4e020d1e',
    LR+'/public_model.json': '8aa04692255e4b865f0c7033a77e73341856d9ca1ffe05575fd4237beabfff2e',
    LR+'/calibration.json': '0970d569a3240fd0f842d805dbf26195191c041ce4fd5f101035230d78789689',
    LR+'/evaluation_inputs/geometry.json': '2b4ca43c4e54d31e2c2c515711b503b66cf46aa3605fe985aadc2e346c68d05f',
    'reviews/sampling_design_output_independent_audit.json': 'f66f6393cd4bdc4a7575965fd646aea20dd278e0374c56433808d7d8d632a952',
    'research_v3/regression_information.py': 'ae9643ebc968a83be39e52ca6678dc2745d413dc6db29b90392a9be7439509cf',
    'research_v3/regression_lr_information.py': '23946428d795a9b0cf928656fce00b10ce00defbc89d18a34899451c27822785',
    'research_v3/regression_lr_distribution.py': 'fa1364c6e75f1ee183201235704edd79ec7de6219222f5b35448f84bb80e1c8f',
    'research_v3/regression_distributions.py': '0e3a3bb99009cbea450d8b87a09d8245c5ce97eedebe3f5b0db8175f088e8c8a',
    'research_v3/budget_distributions.py': '1d1b9902d552a1d207990d86acc74d15c4b78d682a3b67a67bf4e6d0193ea717',
    'research_v3/certified_numeric.py': 'add73a1732962fe358b63fb5d558dc6db7cccb414c38889e4a690eeed417f33e',
    'research_v3/budget_hypervolume.py': '966c13700bc948cddeeee0e2f864029dae83a3ba2ea0277537b8a7be53a97951',
    'research_v3/run_regression_information.py': 'cf8378af50ed7686eb97a065d3e2222ddf2e1901abfa99ef51bd789bea93651c',
    'research_v3/run_regression_lr.py': 'a4746332617618332ee3f326fb21ce99490ca15bcd34c135e7e69ac81ba2bdfb',
}
ROW_HASHES = {
    METHODS[0]: ('d7dae30263436f8633bc32eed033295455eed6e94df32eaff2e6d5f776b88ecc',
                 '2eac49d1adf9c69c910ecfbb3c9e4e10fb030807ee1ff3abae55b9c832394da6',
                 '0eb3e85dad1745bebf5f1d2281a7af73cc228b8094ba52a4d5591496334e1405'),
    METHODS[1]: ('5645010f81e6c3d58f7025dbe03184be27dd853781805bfd5c44b52b1a04c4a9',
                 'be48ef9f4eb7f3a8b9e499f1b68a49ccda977f99e0c69922e532440aac30ff01',
                 '4ad9eed8c9c3caefff76bb14fb493a23e01ff0d04c2b276d71e5b14271f50f36'),
}
SOURCES = tuple(k for k in PINS if k.endswith('.py')) + (
    'research_v3/sampling_design_performance.py', 'research_v3/run_sampling_design_performance.py',
    'research_v3/tests/test_sampling_design_performance.py',
    'research_v3/tests/test_sampling_design_performance_runner.py',
    'reviews/sampling_design_performance_protocol.md',
    'reviews/sampling_design_performance_candidate.md',
    'reviews/sampling_design_performance_design_review.md',
    'reviews/sampling_design_performance_statistical_review.md',
    'reviews/sampling_design_performance_source_index.md',
    'reviews/sampling_design_performance_manuscript_applicability.md',
    'reviews/sampling_design_performance_runner_implementation_review.md',
    'reviews/audit_sampling_design_performance.py',
    'reviews/audit_regression_lr_output.py',
    'reviews/audit_regression_information_output.py',
    'reviews/audit_medium_budget_pre_execution.py',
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
    tick = time.monotonic()
    pins = dict(PINS)
    for method in METHODS:
        for n, digest in zip(BUDGETS, ROW_HASHES[method]):
            pins[f'{PREVIOUS}/rows/{method}_n{n}.json'] = digest
    check_hashes(ROOT, pins)
    if load(ROOT/'reviews/sampling_design_output_independent_audit.json')['status'] != 'passed':
        raise ValueError('Prior public-design audit must have passed')
    record = load(ROOT/LR/'public_model.json')
    public = public_model(record)
    inputs = load(ROOT/PREVIOUS/'public_inputs.json')
    selected = load(ROOT/PREVIOUS/'selected_order.json')
    orders = {METHODS[0]: load(ROOT/PREVIOUS/f'rows/{METHODS[0]}_n960.json')['sampling_keys'],
              METHODS[1]: selected['sampling_keys']}
    if (len(public.features) != 3125 or len(set(public.features)) != 3125
            or any(len(row) != 6 or row[0] != 1 or any(v not in {F(i,4) for i in range(5)} for v in row[1:])
                   for row in public.features)
            or tuple(tuple(map(F,row)) for row in inputs['features']) != public.features
            or tuple(map(F,inputs['scales'])) != public.scales
            or selected['public_identity'] != inputs['public_identity']):
        raise ValueError('Require the unchanged full five-dimensional quarter grid')
    prepared = {}
    for method in METHODS:
        if len(orders[method]) != 960 or len(set(orders[method])) != 960:
            raise ValueError('Require each complete fixed sequence')
        prepared[method] = {}
        for n in BUDGETS:
            old = load(ROOT/PREVIOUS/f'rows/{method}_n{n}.json')
            design = prepare_design(public, orders[method][:n])
            rec = design.as_dict()
            if (old['public_identity'] != inputs['public_identity']
                    or old['sampling_keys'] != orders[method][:n]
                    or old['precision_matrix_exact'] != rec['precision_matrix_exact']
                    or old['covariance_factor_exact'] != rec['inverse_precision_exact']):
                raise ValueError('Public design differs from completed exact-matrix audit')
            prepared[method][str(n)] = rec
    overlap = [len(set(orders[METHODS[0]][:n]) & set(orders[METHODS[1]][:n])) for n in BUDGETS]
    if overlap != [0,17,293]:
        raise ValueError('Unexpected paired overlap')
    output.mkdir(parents=True, exist_ok=False)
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
    shutil.copyfile(ROOT/LR/'calibration.json', output/'calibration.json')
    (output/'evaluation_inputs').mkdir()
    shutil.copyfile(ROOT/LR/'evaluation_inputs/geometry.json', output/'evaluation_inputs/geometry.json')
    protocol = {'world_count': WORLD_COUNT, 'replications_per_world': REPLICATIONS,
        'methods': METHODS, 'budgets': BUDGETS, 'new_stream_namespace': NAMESPACE,
        'bit_generator': 'PCG64', 'normal_call': 'one scalar standard_normal per ascending union key',
        'maximum_union_size': 1627, 'overlap_by_budget': overlap,
        'new_scalar_responses': 312384, 'unique_method_key_reads': 368640,
        'view_response_reads': 483840, 'repeated_budget_view_reads': 115200,
        'new_statistics_updates': 368640, 'new_recommendations': 1152,
        'compute_processes': 3, 'per_world_body_seconds_limit': BODY_SECONDS,
        'optimization_tolerance_exact': TOLERANCE, 'risk_quantum_exact': QUANTUM,
        'max_evaluations_per_design': MAX_EVALUATIONS,
        'primary_rho': '9/10', 'primary_tests': 9, 'test': 'two-sided exact conditional McNemar',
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
        'preparation_seconds': time.monotonic()-tick, 'new_scalar_calls': 0,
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
        for method in METHODS:
            statistics = RegressionStatistics(public)
            for n in BUDGETS:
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
        event(journal, identity | {'event': 'all_six_recommendations_saved', 'recommendations': saved,
            'cache_counts': cache.counts(), 'new_statistics_updates': stats_updates})
        # Analytic truth is first loaded here, after all six persisted decisions.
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
    save(shard/'started.json', {'world_index': world, 'timestamp_ns': started_ns,
        'ready_sha256': sha(output/'ready.json'), 'pre_audit_sha256': sha(pre_audit),
        'audit_source_sha256': sha(ROOT/AUDITOR)})
    start = time.monotonic()
    rows, pair_counts = [], []
    context = {'world_index': world}
    try:
        public = public_model(load(output/'public_model.json'))
        orders = load(output/'orders.json')
        prepared = load(output/'prepared_designs.json')
        designs = {m: {n: load_prepared_design(public, prepared[m][str(n)]) for n in BUDGETS} for m in METHODS}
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
        expected = {(w,r,n,m) for r in range(REPLICATIONS) for n in BUDGETS for m in METHODS}
        if (len(current) != len(expected) or {(r['world_index'],r['replication'],r['budget'],r['method']) for r in current} != expected
                or summary['replications_completed'] != REPLICATIONS or summary['new_scalar_responses'] != 1627*REPLICATIONS):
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
    for key, expected in {'new_scalar_responses':312384,'new_statistics_updates':368640,
                          'view_response_reads':483840,'unique_method_key_reads':368640,
                          'repeated_budget_view_reads':115200,'new_recommendations':1152}.items():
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
