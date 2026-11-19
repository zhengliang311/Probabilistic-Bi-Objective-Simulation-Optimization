"""Prepare, then execute the prespecified 3125-design development diagnostic."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from fractions import Fraction as F
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
import scipy
from scipy.stats import beta

from .budget_distributions import critical_values, nct_upper_critical
from .budget_hypervolume import optimal_hypervolume
from .location_scale_problem import exact_hypervolume
from .medium_budget_problem import make_problem, fixed_order, classify_truth, RawSampler, WORLD_PARAMETERS, Z_HIGH, Z_LOW
from .medium_budget_inference import METHODS, SufficientStatistics, recommend

BUDGETS = (60, 240, 960)
REPLICATIONS = 64
RHOS = (F('0.5'), F('0.8'), F('0.9'), F(1))
ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('research_v3/run_medium_budget.py', 'research_v3/medium_budget_problem.py',
           'research_v3/medium_budget_inference.py', 'research_v3/budget_distributions.py',
           'research_v3/budget_hypervolume.py', 'research_v3/certified_numeric.py',
           'research_v3/location_scale_problem.py', 'reviews/medium_budget_predeclared_design.md',
           'reviews/medium_budget_statistical_review.md', 'reviews/medium_budget_design_review.md')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def serial(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, dict):
        return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(x) for x in value]
    if isinstance(value, np.generic):
        return value.item()
    return value


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f'Refusing to overwrite {path}')
    temporary = path.with_suffix(path.suffix+'.tmp')
    with temporary.open('x', encoding='utf-8') as handle:
        json.dump(serial(value), handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def event(handle, record):
    handle.write(json.dumps(serial(record), ensure_ascii=False, allow_nan=False)+'\n')
    handle.flush()
    os.fsync(handle.fileno())


def prepare(output):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    problem, source_hashes = make_problem(), {}
    for name in SOURCES:
        target = output/'source_snapshot'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes())
        source_hashes[name] = sha(target)
    order = fixed_order(problem)
    protocol = {'role': 'prespecified_favorable_structure_budget_development_diagnostic',
                'public_problem': asdict(problem), 'order': order,
                'order_rng': 'SeedSequence([20260909,3125,5]); one shared response-independent permutation',
                'raw_rng': 'SeedSequence([20260909,731094,world_index,seed]); independent world/seed streams',
                'fixed_worlds': WORLD_PARAMETERS, 'seeds': list(range(REPLICATIONS)),
                'budgets': BUDGETS, 'rhos': RHOS, 'methods': METHODS, 'beta': '9/10', 'delta': '1/20',
                'sampling': 'each distinct design at most once per run; methods and budgets share prefixes',
                'expected_runs': 192, 'expected_method_budget_records': 1152,
                'expected_raw_calls': 184320, 'external_evaluation_simulations': 0,
                'statistical_scope': 'per_fixed_N_uniform_correct_ideal_Gaussian_family; not_optional_stopping_or_all_looks_joint',
                'interval_scope': 'pointwise_two_sided_95_percent_Clopper_Pearson; separate_one_sided_unsafe_upper',
                'numerical_scope': 'outward_statistics_of_exact_binary64_responses; finite_PRNG_not_certified_ideal_Gaussian',
                'reservation_policy': 'fsync reserve batches of at most64 keys before calls; fsync returned batch; failures not replayed; unmatched reserved keys remain charged separately from completed responses',
                'failure_policy': 'stop_and_preserve; never_automatically_replace_or_resume',
                'source_hashes': source_hashes,
                'environment': {'python': sys.version, 'numpy': np.__version__, 'scipy': scipy.__version__}}
    save(output/'protocol.json', protocol)
    calibration, information = {}, []
    for n in BUDGETS:
        begin = time.monotonic()
        precision = sum((1/problem.scales[k]**2 for k in order[:n]), F(0))
        endpoints = {name: nct_upper_critical(n-1, (Z_HIGH*s)**2*precision)
                     for name, s in (('minimum_scale', min(problem.scales)), ('maximum_scale', max(problem.scales)))}
        calibration[str(n)] = {'sample_size': n, 'precision_exact': str(precision),
                               'rectangle': critical_values(n-1), 'endpoint': endpoints,
                               'preparation_seconds': time.monotonic()-begin}
        information.append({'budget': n, 'fraction_of_domain': n/3125, 'precision_exact': str(precision),
                            'theta_sd_at_v1': 1/math.sqrt(float(precision)),
                            'variance_estimator_coefficient_of_variation': math.sqrt(2/(n-1)),
                            'fisher_information_theta_at_v1': float(precision),
                            'fisher_information_variance_at_v1': n/2,
                            'observed_min_scale': str(min(problem.scales[k] for k in order[:n])),
                            'observed_max_scale': str(max(problem.scales[k] for k in order[:n]))})
        print(f'Prepared and verified N={n} criticals', flush=True)
    save(output/'calibration.json', calibration)
    save(output/'information.json', information)
    begin = time.monotonic()
    prior = classify_truth(problem, problem.theta_bounds[1], problem.variance_bounds[1])
    worlds = []
    for index, (theta, variance) in enumerate(WORLD_PARAMETERS):
        truth = classify_truth(problem, theta, variance)
        if truth['uncertain_keys'] or truth['optimum_lower_exact'] != truth['optimum_upper_exact'] or F(truth['optimum_lower_exact']) <= 0:
            raise ArithmeticError('Truth or positive reference not resolved; no random experiment started')
        truth['world_index'] = index
        truth['prior_relative_hypervolume_exact'] = str(F(prior['optimum_lower_exact'])/F(truth['optimum_lower_exact']))
        truth['margin_restricted_optima'] = []
        for margin in (F('0.02'), F('0.05')):
            row = classify_truth(problem, theta+margin, variance)
            truth['margin_restricted_optima'].append({'additional_quantile_margin': str(margin),
                'optimum_lower_exact': row['optimum_lower_exact'], 'optimum_upper_exact': row['optimum_upper_exact'],
                'uncertain_count': len(row['uncertain_keys']), 'optimizer_keys': row['optimizer_keys']})
        truth['minimum_absolute_quantile_margin_diagnostic'] = min(abs(float(mean+theta+(Z_LOW+Z_HIGH)/2*s))
            for mean, s in zip(problem.means, problem.scales))  # v=1 in every prespecified world
        worlds.append(truth)
    if prior['uncertain_keys'] or prior['optimum_lower_exact'] != prior['optimum_upper_exact']:
        raise ArithmeticError('Prior reference unresolved')
    save(output/'geometry.json', {'prior': prior, 'worlds': worlds, 'evaluation_seconds': time.monotonic()-begin,
                                 'all_designs_examined': 3125, 'oracle_role': 'evaluation_only', 'simulator_calls': 0})
    save(output/'ready.json', {'source_hashes': source_hashes,
        'input_hashes': {name: sha(output/name) for name in ('protocol.json', 'calibration.json', 'information.json', 'geometry.json')},
        'preparation_seconds': time.monotonic()-started, 'raw_calls': 0})
    return {'status': 'prepared_without_random_responses', 'output': str(output), 'seconds': time.monotonic()-started,
            'prior_hypervolume': prior['optimum_lower_exact'],
            'world_optima': [w['optimum_lower_exact'] for w in worlds]}


def cp(successes, total):
    return [0.0 if successes == 0 else float(beta.ppf(.025, successes, total-successes+1)),
            1.0 if successes == total else float(beta.ppf(.975, successes+1, total-successes))]


def evaluate(problem, recommendation, truth, prior, responses):
    feasible = set(truth['feasible_keys'])
    selected = recommendation['recommended_keys']
    hv = exact_hypervolume(problem.objectives, [k for k in selected if k in feasible])
    h0, hp = F(truth['optimum_lower_exact']), F(prior['optimum_lower_exact'])
    unsafe, empty = any(k not in feasible for k in selected), not selected
    theta, variance = F(truth['theta']), F(truth['variance'])
    table = {F(row['scale']): row for row in recommendation['q_bound_table']}
    excess = {kind: [float(F(table[s][kind+'_upper'])-theta-(Z_LOW+Z_HIGH)/2*s)
                    for s in problem.scales] for kind in ('raw', 'used')}  # all study worlds v=1
    standardized = np.asarray([(value-float(problem.means[k]+theta))/float(s)/math.sqrt(float(variance))
                              for k, value in responses for s in (problem.scales[k],)])
    centered = standardized-standardized.mean()
    moment2 = float(np.mean(centered**2))
    return {'unsafe': unsafe, 'empty': empty, 'feasible_hypervolume_exact': str(hv),
            'relative_hypervolume_exact': str(hv/h0), 'relative_hypervolume': float(hv/h0),
            'feasible_hypervolume_loss_exact': str(h0-hv), 'feasible_hypervolume_loss': float(h0-hv),
            'prior_gain_exact': str(hv-hp), 'prior_relative_hypervolume': float(hp/h0),
            'safe_quality_success': {str(rho): not empty and not unsafe and hv >= rho*h0 for rho in RHOS},
            'accepted_count': len(recommendation['accepted_keys']),
            'minimum_selected_true_quantile_margin_diagnostic': min((-float(problem.means[k]+theta+(Z_LOW+Z_HIGH)/2*problem.scales[k]) for k in selected), default=None),
            'theta_estimate_error_diagnostic': float(F(recommendation['theta_estimate_interval'][1])-theta),
            'variance_estimate_error_diagnostic': float(F(recommendation['variance_estimate_interval'][1])-variance),
            'quantile_bound_excess_diagnostic': {kind: {'minimum': min(values), 'mean': float(np.mean(values)), 'maximum': max(values),
                                                         'undercoverage_count': sum(x < 0 for x in values)} for kind, values in excess.items()},
            'standardized_innovations_diagnostic': {'mean': float(standardized.mean()), 'centered_second_moment': moment2,
                'skewness': float(np.mean(centered**3))/moment2**1.5 if moment2 else None,
                'excess_kurtosis': float(np.mean(centered**4))/moment2**2-3 if moment2 else None}}


def summarize(rows):
    cells, paired_methods, paired_budgets = [], [], []
    for world in range(len(WORLD_PARAMETERS)):
        for n in BUDGETS:
            for method in METHODS:
                selected = [r for r in rows if r['world_index'] == world and r['budget'] == n and r['method'] == method]
                if len(selected) != REPLICATIONS or len({r['seed'] for r in selected}) != REPLICATIONS:
                    raise ArithmeticError('Incomplete or duplicated result cell')
                cell = {'world_index': world, 'budget': n, 'method': method, 'replications': REPLICATIONS}
                for metric in ('unsafe', 'empty'):
                    count = sum(r[metric] for r in selected)
                    cell[metric] = {'count': count, 'proportion': count/REPLICATIONS, 'pointwise_two_sided_95_cp': cp(count, REPLICATIONS)}
                u = cell['unsafe']['count']
                cell['unsafe']['pointwise_one_sided_95_upper'] = 1.0 if u == REPLICATIONS else float(beta.ppf(.95, u+1, REPLICATIONS-u))
                cell['success'] = {}
                for rho in RHOS:
                    count = sum(r['safe_quality_success'][str(rho)] for r in selected)
                    cell['success'][str(rho)] = {'count': count, 'proportion': count/REPLICATIONS, 'pointwise_two_sided_95_cp': cp(count, REPLICATIONS)}
                for metric in ('relative_hypervolume', 'feasible_hypervolume_loss', 'accepted_count', 'prior_relative_hypervolume', 'inference_seconds'):
                    cell['mean_'+metric] = float(np.mean([r[metric] for r in selected]))
                cell['mean_quantile_upper_excess'] = {kind: float(np.mean([r['quantile_bound_excess_diagnostic'][kind]['mean'] for r in selected]))
                                                      for kind in ('raw', 'used')}
                cells.append(cell)
            index = {(r['method'], r['seed']): r for r in rows if r['world_index'] == world and r['budget'] == n}
            for rho in RHOS:
                delta = [int(index[(METHODS[1], s)]['safe_quality_success'][str(rho)])-int(index[(METHODS[0], s)]['safe_quality_success'][str(rho)]) for s in range(REPLICATIONS)]
                paired_methods.append({'world_index': world, 'budget': n, 'rho': str(rho), 'band_only_success': delta.count(1),
                                       'rectangle_only_success': delta.count(-1), 'same_outcome': delta.count(0), 'paired_mean_difference': sum(delta)/REPLICATIONS})
        for method in METHODS:
            index = {(r['budget'], r['seed']): r for r in rows if r['world_index'] == world and r['method'] == method}
            for low, high in zip(BUDGETS[:-1], BUDGETS[1:]):
                for rho in RHOS:
                    delta = [int(index[(high, s)]['safe_quality_success'][str(rho)])-int(index[(low, s)]['safe_quality_success'][str(rho)]) for s in range(REPLICATIONS)]
                    paired_budgets.append({'world_index': world, 'method': method, 'low_budget': low, 'high_budget': high, 'rho': str(rho),
                                          'improved_count': delta.count(1), 'worsened_count': delta.count(-1), 'same_count': delta.count(0), 'paired_mean_difference': sum(delta)/REPLICATIONS})
    return {'cells': cells, 'paired_method_success': paired_methods, 'paired_budget_success': paired_budgets}


def execute(output):
    output = Path(output).resolve()
    ready = json.loads((output/'ready.json').read_text(encoding='utf-8'))
    for name, digest in ready['input_hashes'].items():
        if sha(output/name) != digest:
            raise ArithmeticError('Prepared input changed: '+name)
    for name, digest in ready['source_hashes'].items():
        if sha(ROOT/name) != digest or sha(output/'source_snapshot'/name) != digest:
            raise ArithmeticError('Prepared source changed: '+name)
    save(output/'started.json', {'state': 'started_once', 'timestamp_ns': time.time_ns(), 'ready_sha256': sha(output/'ready.json')})
    protocol = json.loads((output/'protocol.json').read_text(encoding='utf-8'))
    calibration = json.loads((output/'calibration.json').read_text(encoding='utf-8'))
    problem, order = make_problem(), tuple(protocol['order'])
    counts = {'reserved': 0, 'completed': 0, 'independent_evaluation_calls': 0, 'runs_completed': 0,
              'sampling_seconds': 0.0, 'statistics_seconds': 0.0, 'inference_seconds': 0.0, 'evaluation_seconds': 0.0}
    rows, started, context = [], time.monotonic(), {}
    try:
        with (output/'events.jsonl').open('x', encoding='utf-8') as journal:
            for world_index, (theta, variance) in enumerate(WORLD_PARAMETERS):
                for seed in range(REPLICATIONS):
                    run_id = f'world{world_index}_seed{seed:02d}'
                    context = {'run_id': run_id, 'world_index': world_index, 'seed': seed}
                    sampler, stats = RawSampler(problem, theta, variance, world_index, seed), SufficientStatistics(problem)
                    responses, saved = [], []
                    for n in BUDGETS:
                        while len(responses) < n:
                            begin, end = len(responses), min(n, len(responses)+64)
                            batch_keys = order[begin:end]
                            event(journal, {'event': 'reserved', **context, 'start_index': begin, 'keys': batch_keys})
                            counts['reserved'] += len(batch_keys)
                            batch = []
                            for key in batch_keys:
                                tick = time.monotonic()
                                value = sampler.observe(key)
                                counts['sampling_seconds'] += time.monotonic()-tick
                                counts['completed'] += 1
                                tick = time.monotonic()
                                stats.observe(key, value)
                                counts['statistics_seconds'] += time.monotonic()-tick
                                batch.append({'key': key, 'response_hex': value.hex()})
                                responses.append((key, value))
                            event(journal, {'event': 'completed', **context, 'start_index': begin, 'responses': batch})
                        for method in METHODS:
                            tick = time.monotonic()
                            recommendation = recommend(problem, stats, calibration[str(n)], method)
                            elapsed = time.monotonic()-tick
                            counts['inference_seconds'] += elapsed
                            path = output/'recommendations'/f'{run_id}_n{n}_{method}.json'
                            save(path, {'run_id': run_id, 'budget': n, 'inference_seconds': elapsed, **recommendation})
                            saved.append((n, method, recommendation, str(path.relative_to(output)), sha(path), elapsed))
                            event(journal, {'event': 'recommendation_saved', **context, 'budget': n, 'method': method,
                                            'path': str(path.relative_to(output)), 'sha256': saved[-1][4]})
                    # All six data-based decisions for this run are already stored.
                    tick = time.monotonic()
                    geometry = json.loads((output/'geometry.json').read_text(encoding='utf-8'))
                    evaluated = []
                    for n, method, recommendation, path, digest, elapsed in saved:
                        row = {**context, 'budget': n, 'method': method, 'recommendation_path': path,
                               'recommendation_sha256': digest, 'inference_seconds': elapsed,
                               **evaluate(problem, recommendation, geometry['worlds'][world_index], geometry['prior'], responses[:n])}
                        rows.append(row)
                        evaluated.append(row)
                    save(output/'evaluations'/f'{run_id}.json', evaluated)
                    counts['evaluation_seconds'] += time.monotonic()-tick
                    counts['runs_completed'] += 1
                    event(journal, {'event': 'run_evaluated', **context, 'records': len(evaluated), 'all_keys_unique': len(stats.used) == 960})
                    if (seed+1) % 8 == 0:
                        print(f'world={world_index} runs={seed+1}/64; total_raw_calls={counts["completed"]}', flush=True)
    except BaseException as error:
        save(output/'failure.json', {'exception': type(error).__name__, 'message': str(error), 'context': context,
                                    'counts': counts, 'unmatched_reservations_remain_charged': True})
        raise
    try:
        if counts['reserved'] != 184320 or counts['completed'] != 184320 or len(rows) != 1152:
            raise ArithmeticError('Final counts differ from protocol')
        result = {'role': protocol['role'], 'counts': counts, 'method_budget_records': len(rows),
                  'wall_seconds': time.monotonic()-started, 'preparation_seconds': ready['preparation_seconds'],
                  'protocol_sha256': sha(output/'protocol.json'), 'ready_sha256': sha(output/'ready.json'),
                  'events_sha256': sha(output/'events.jsonl'), 'source_hashes': ready['source_hashes'], **summarize(rows)}
        save(output/'results.json', rows)
        save(output/'summary.json', result)
    except BaseException as error:
        save(output/'failure.json', {'exception': type(error).__name__, 'message': str(error),
             'context': {'operation': 'final_aggregation_and_save'}, 'counts': counts,
             'unmatched_reservations_remain_charged': True})
        raise
    return {'status': 'completed_development_only', 'counts': counts, 'method_budget_records': len(rows), 'wall_seconds': result['wall_seconds']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'execute'))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps((prepare if args.action == 'prepare' else execute)(args.output), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
