"""Fixed shared-observation development experiment across nine model structures."""
import argparse
from fractions import Fraction as F
import gzip
import json
import math
from pathlib import Path
import time

import numpy as np
from threadpoolctl import threadpool_limits

from .full_domain_lr_information import recommend_from_snapshot as recommend_lr
from .radial_recommendation import prepare_margins, recommend_from_snapshot as recommend_directional
from .regression_information import RegressionStatistics, load_prepared_design
from .run_regression_lr import public_model, evaluate

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / 'outputs/model_structure_panel'
OUTPUT = ROOT / 'outputs/model_structure_development'
METHODS = ('directional_tolerance', 'joint_likelihood')
ROOT_ENTROPY = (20260921, 2400921)


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8') as handle:
        return json.load(handle)


def save(path, data, compressed=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    opener = gzip.open if compressed else open
    with opener(path, 'xt', encoding='utf-8') as handle:
        json.dump(data, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


class ModelSampler:
    """One scalar normal per key; failed attempts remain consumed.

    normal_source is a deterministic test interface and is rejected by the
    formal runner. The generator never receives evaluation geometry.
    """
    def __init__(self, public, coefficients, model_index, replication, normal_source=None):
        if (len(public.features) != 3125 or len(coefficients) != 6
                or not 0 <= model_index < 9 or not 0 <= replication < 32):
            raise ValueError('Require one prescribed model and replication on the full domain')
        self.features, self.scales = public.features, public.scales
        self.coefficients = tuple(map(F, coefficients))
        self.seed_entropy = ROOT_ENTROPY + (model_index, replication)
        self.attempted = self.completed = 0
        self.failed, self.failed_key = False, None
        if normal_source is None:
            generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(self.seed_entropy)))
            self._normal = generator.standard_normal
            self.normal_source_kind = 'numpy_generator_standard_normal'
        else:
            self._normal = normal_source
            self.normal_source_kind = 'injected_test_source'

    def draw(self, key):
        if self.failed:
            raise RuntimeError('A scalar attempt failed; this sampler cannot be retried')
        if self.completed == 3125:
            raise StopIteration('All prescribed responses have been generated')
        if key != self.completed:
            raise ValueError('Draw each key once in ascending order')
        self.attempted += 1
        try:
            z = float(self._normal())
            mean = sum((phi * coefficient for phi, coefficient in zip(
                self.features[key], self.coefficients)), F(0))
            response = float(mean) + float(self.scales[key]) * z
            if not math.isfinite(z) or not math.isfinite(response):
                raise ValueError('The normal source or response is nonfinite')
        except BaseException:
            self.failed, self.failed_key = True, key
            raise
        self.completed += 1
        return {'standard_normal_hex': z.hex(), 'response_hex': response.hex()}


def load_context(model_index):
    from .run_model_structure_calibration import load_calibration
    definitions = read(PANEL / 'model_definitions.json')
    if type(model_index) is not int or not 0 <= model_index < len(definitions['models']):
        raise ValueError('Unknown prescribed model index')
    model = definitions['models'][model_index]
    scale_id = model['scale_id']
    public = public_model(read(PANEL / 'public' / f'{scale_id}.json.gz'))
    prepared = read(PANEL / 'prepared' / f'{scale_id}.json.gz')
    design = load_prepared_design(public, prepared)
    if design.sampling_keys != tuple(range(3125)) or definitions['true_variance_multiplier_exact'] != '1':
        raise ValueError('Require the prescribed full-domain sampling order and unit variance multiplier')
    calibration = load_calibration(public, prepared, scale_id)
    coefficients = next(g['coefficients_exact'] for g in definitions['gradients'] if g['id'] == model['gradient_id'])
    return {'public': public, 'design': design, 'prepared_identity': prepared['prepared_identity'],
            'model': model, 'coefficients': coefficients, **calibration,
            'margins': prepare_margins(public, calibration['h_exact'], calibration['critical']),
            'lr_calibration': read(ROOT / 'outputs/full_domain_budget_performance/calibration.json')['3125']}


def fixed_context_record(ctx):
    return {'public_identity': ctx['public'].public_identity, 'prepared_identity': ctx['prepared_identity'],
            'critical_upper_exact': str(ctx['critical']),
            'joint_likelihood_critical_exact': ctx['lr_calibration']['c_upper'],
            'calibration_metadata': ctx['calibration_metadata']}


def prepare():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    definitions = read(PANEL / 'model_definitions.json')
    design = read(PANEL / 'development_design.json')
    if (design['replications_per_model'] != 32 or design['models'] != 9
            or design['budget_per_method'] != 3125 or tuple(design['root_entropy']) != ROOT_ENTROPY
            or len(definitions['models']) != 9 or tuple(design['methods']) != METHODS):
        raise ValueError('The development design differs from the fixed nine-model experiment')
    contexts = {}
    for index, model in enumerate(definitions['models']):
        if model['scale_id'] not in contexts:
            contexts[model['scale_id']] = fixed_context_record(load_context(index))
    OUTPUT.mkdir(parents=True, exist_ok=False)
    protocol = dict(design, models=definitions['models'], scale_contexts=contexts,
        coefficients={g['id']: g['coefficients_exact'] for g in definitions['gradients']},
        sampling_order='one scalar standard_normal for each ascending key 0..3124',
        response_rule='float(exact_mean)+float(exact_relative_scale)*binary64_standard_normal',
        raw_record_columns=['standard_normal_hex', 'response_hex'],
        raw_key_rule='zero-based line index',
        failure_policy='preserve reserved and attempted identities; no resampling, replacement or automatic replay',
        scope='Fixed developmental comparison across nine known-relative-scale Gaussian models; no independent superiority claim.')
    save(OUTPUT / 'protocol.json', protocol)
    print(json.dumps({'status': 'prepared', 'planned_new_simulation_evaluations': 900000,
                      'planned_new_recommendations': 576, 'new_simulation_evaluations': 0}), flush=True)


def snapshot_record(snapshot):
    pair = lambda value: [str(value.lo), str(value.hi)]
    return {'coefficient_estimate_intervals': [pair(x) for x in snapshot['coefficient_intervals']],
            'sse_interval': pair(snapshot['sse']), 'sse_natural_interval': pair(snapshot['sse_natural']),
            'sse_nonnegative_intersection_applied': snapshot['sse_nonnegative_intersection_applied']}


def run_pair(directory, model_index, replication, ctx):
    directory.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    identity = {'model_id': ctx['model']['id'], 'model_index': model_index, 'replication': replication}
    public = ctx['public']
    sampler = ModelSampler(public, ctx['coefficients'], model_index, replication)
    if sampler.normal_source_kind != 'numpy_generator_standard_normal':
        raise ValueError('Formal development requires the prescribed generator')
    save(directory / 'reservation.json', identity | {
        'seed_entropy': list(sampler.seed_entropy), 'reserved_keys': 3125, 'actual_calls_at_reservation': 0})
    updates = saved_recommendations = 0
    inference_times = {}
    try:
        statistics = RegressionStatistics(public)
        with gzip.open(directory / 'responses.jsonl.gz', 'xt', encoding='utf-8', compresslevel=1) as raw:
            for key in range(3125):
                sample = sampler.draw(key)
                raw.write(json.dumps([sample['standard_normal_hex'], sample['response_hex']], separators=(',', ':')) + '\n')
                statistics.observe(key, float.fromhex(sample['response_hex']))
                updates += 1
        snapshot = statistics.snapshot(ctx['design'])
        save(directory / 'statistics.json', snapshot_record(snapshot) | identity | {
            'budget': 3125, 'public_identity': public.public_identity, 'prepared_identity': ctx['prepared_identity']})
        sampling_and_statistics_seconds = time.perf_counter() - started
        recommendations = {}
        for method in METHODS:
            tick = time.perf_counter()
            if method == 'directional_tolerance':
                rec = recommend_directional(public, snapshot, ctx['margins'])
                rec['statistical_scope'] = ('Fixed finite-direction tolerance calibration: content at least '
                    '2850/2999 with calibration confidence at least 2999/3000 for this relative-scale structure.')
            else:
                rec = recommend_lr(public, snapshot, ctx['design'], ctx['lr_calibration'],
                    optimization_tolerance=F(1, 10**8), max_evaluations_per_design=12, quantum=F(1, 10**12))
            inference_times[method] = time.perf_counter() - tick
            rec.update(identity, method=method, inference_seconds=inference_times[method], statistics_source='statistics.json')
            save(directory / (method + '.json.gz'), rec, compressed=True)
            saved_recommendations += 1
            recommendations[method] = rec
        # Both recommendations are persisted before the evaluator reads truth.
        truth = next(x for x in read(PANEL / 'evaluation_inputs/truths.json')['worlds'] if x['model_id'] == identity['model_id'])
        row = identity | {'status': 'completed'}
        row.update({method: evaluate(public, recommendations[method], truth) for method in METHODS})
        counts = {'reserved_simulation_evaluations': 3125, 'simulator_calls_attempted': sampler.attempted,
            'new_simulation_evaluations': sampler.completed, 'new_statistics_updates': updates,
            'new_recommendations': saved_recommendations, 'sampling_and_statistics_seconds': sampling_and_statistics_seconds,
            'inference_seconds': inference_times, 'total_seconds': time.perf_counter() - started,
            'lr_nonconverged_design_count': recommendations['joint_likelihood']['nonconverged_design_count'],
            'lr_missing_finite_lower_count': recommendations['joint_likelihood']['missing_finite_lower_count']}
        save(directory / 'evaluation.json', row | {'counts': counts})
        return row, counts
    except BaseException as error:
        save(directory / 'failure.json', identity | {'exception': type(error).__name__, 'message': str(error),
            'reserved_simulation_evaluations': 3125, 'simulator_calls_attempted': sampler.attempted,
            'new_simulation_evaluations': sampler.completed, 'new_statistics_updates': updates,
            'saved_recommendations': saved_recommendations, 'failed_key': sampler.failed_key,
            'total_seconds': time.perf_counter() - started})
        raise


def execute_model(model_index):
    protocol = read(OUTPUT / 'protocol.json')
    if type(model_index) is not int or not 0 <= model_index < 9:
        raise ValueError('Unknown model index')
    model = protocol['models'][model_index]
    directory = OUTPUT / 'models' / model['id']
    directory.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    rows, counts = [], []
    try:
        ctx = load_context(model_index)
        if (ctx['model'] != model or ctx['coefficients'] != protocol['coefficients'][model['gradient_id']]
                or fixed_context_record(ctx) != protocol['scale_contexts'][model['scale_id']]):
            raise ValueError('A model or fixed recommendation constant changed after preparation')
        with threadpool_limits(limits=1):
            for replication in range(protocol['replications_per_model']):
                row, cost = run_pair(directory / f'rep{replication:02d}', model_index, replication, ctx)
                rows.append(row)
                counts.append(cost)
                if len(rows) % 4 == 0:
                    progress = {'model_id': model['id'], 'completed': len(rows), 'planned': 32,
                        'new_simulation_evaluations': sum(x['new_simulation_evaluations'] for x in counts),
                        'seconds': time.perf_counter() - started}
                    with (directory / 'progress.json').open('w', encoding='utf-8') as handle:
                        json.dump(progress, handle)
                    print(json.dumps(progress), flush=True)
        result = {'status': 'completed', 'model_id': model['id'], 'model_index': model_index,
                  'rows': rows, 'counts': counts, 'total_seconds': time.perf_counter() - started}
        save(directory / 'result.json', result)
        return result
    except BaseException as error:
        save(directory / 'failure.json', {'model_id': model['id'], 'model_index': model_index,
            'exception': type(error).__name__, 'message': str(error), 'completed_pairs': len(rows),
            'completed_pair_counts': counts, 'seconds': time.perf_counter() - started})
        raise


def collect():
    from .model_structure_development_summary import summarize
    protocol = read(OUTPUT / 'protocol.json')
    model_ids = [x['id'] for x in protocol['models']]
    models = [read(OUTPUT / 'models' / model_id / 'result.json') for model_id in model_ids]
    if any(x['status'] != 'completed' or x['model_id'] != model_id for x, model_id in zip(models, model_ids)):
        raise ValueError('Every prescribed model must finish before the full developmental summary')
    rows = [row for model in models for row in model['rows']]
    costs = [cost for model in models for cost in model['counts']]
    summary = summarize(rows, model_ids, replications=protocol['replications_per_model'])
    counts = {key: sum(x[key] for x in costs) for key in (
        'reserved_simulation_evaluations', 'simulator_calls_attempted', 'new_simulation_evaluations',
        'new_statistics_updates', 'new_recommendations', 'lr_nonconverged_design_count', 'lr_missing_finite_lower_count')}
    if (counts['new_simulation_evaluations'] != protocol['planned_new_simulation_evaluations']
            or counts['new_recommendations'] != protocol['planned_new_recommendations']):
        raise ValueError('Actual response or recommendation counts differ from the fixed experiment')
    summary.update(counts, status='completed', scope=protocol['scope'], scale_contexts=protocol['scale_contexts'],
        inference_seconds={method: sum(x['inference_seconds'][method] for x in costs) for method in METHODS},
        model_elapsed_seconds=[x['total_seconds'] for x in models])
    save(OUTPUT / 'results.json', rows)
    save(OUTPUT / 'summary.json', summary)
    print(json.dumps({'status': 'completed', **counts}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'execute-model', 'collect'))
    parser.add_argument('--model-index', type=int)
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    elif args.action == 'collect':
        collect()
    else:
        execute_model(args.model_index)
