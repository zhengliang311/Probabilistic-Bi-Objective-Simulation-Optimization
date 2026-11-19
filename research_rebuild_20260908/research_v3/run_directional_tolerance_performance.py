"""Paired development comparison after independent finite-direction calibration."""
from __future__ import annotations

from fractions import Fraction as F
import json
from pathlib import Path
import time

from .full_domain_budget_performance import exact_conditional_pvalue, holm_adjust, RHOS
from .radial_recommendation import prepare_margins, recommend_from_snapshot
from .run_regression_lr import public_model, snapshot, evaluate

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'outputs/full_domain_budget_performance'
CALIBRATION = ROOT / 'outputs/directional_tolerance_calibration'
HEMISPHERE = ROOT / 'outputs/hemisphere_performance'
OUTPUT = ROOT / 'outputs/directional_tolerance_performance'
METHOD = 'directional_tolerance'
BASELINES = ('joint_likelihood', 'hemisphere')
EXPECTED = {(w, r) for w in range(3) for r in range(64)}
SCOPE = ('Independent finite-direction tolerance calibration: with calibration probability '
         'at least 999/1000 the simultaneous coverage content is at least 950/999; '
         'coverage for independent future observations, including calibration randomness, '
         'is at least 19/20. These reused development observations are not independent confirmation.')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def paired_index(rows):
    index = {(x['world_index'], x['replication']): x for x in rows}
    if len(rows) != 192 or set(index) != EXPECTED:
        raise ValueError('Require all 192 distinct paired development identities')
    return index


def validate_calibration(calibration, public, geometry):
    expected = {'status': 'completed', 'samples': 131072, 'order_statistic': 125316,
                'calibration_error_exact': '1/1000', 'conditional_content_exact': '950/999',
                'marginal_coverage_lower_exact': '19/20',
                'geometry_source': 'outputs/radial_quantile_calibration/geometry.json'}
    if any(calibration.get(key) != value for key, value in expected.items()):
        raise ValueError('Calibration does not match the prespecified tolerance construction')
    if (calibration['public_identity'] != public.public_identity
            or geometry['public_identity'] != public.public_identity
            or calibration['prepared_identity'] != geometry['prepared_identity']
            or geometry['degrees'] != 3119):
        raise ValueError('Calibration, geometry and observations use different fixed designs')
    critical = F(calibration['critical_upper_exact'])
    if critical <= 0:
        raise ValueError('The recommendation rule requires a positive critical value')
    return critical


def summarize(rows):
    index = paired_index(rows)
    cells, comparisons = [], []
    for world in range(3):
        selected = [index[world, replication] for replication in range(64)]
        cell = {'world_index': world, 'replications': 64, 'budget_per_method': 3125}
        for method in (METHOD, *BASELINES):
            outcomes = [x[method] for x in selected]
            cell[method] = {
                'unsafe_count': sum(x['unsafe'] for x in outcomes),
                'empty_count': sum(x['empty'] for x in outcomes),
                'safe_quality_success_counts': {
                    rho: sum(x['safe_quality_success'][rho] for x in outcomes) for rho in RHOS},
                'mean_relative_hypervolume_exact': str(sum(
                    (F(x['relative_hypervolume_exact']) for x in outcomes), F(0)) / 64),
                'mean_accepted_count': sum(x['accepted_count'] for x in outcomes) / 64}
        cell['paired_hypervolume'] = {}
        for baseline in BASELINES:
            differences = [F(x[METHOD]['relative_hypervolume_exact'])
                           - F(x[baseline]['relative_hypervolume_exact']) for x in selected]
            cell['paired_hypervolume'][baseline] = {
                'improved': sum(d > 0 for d in differences),
                'worsened': sum(d < 0 for d in differences),
                'unchanged': sum(d == 0 for d in differences),
                'mean_difference_exact': str(sum(differences, F(0)) / 64),
                'worsened_replications': [r for r, d in enumerate(differences) if d < 0]}
            for rho in RHOS:
                new_only = sum(x[METHOD]['safe_quality_success'][rho]
                               and not x[baseline]['safe_quality_success'][rho] for x in selected)
                baseline_only = sum(x[baseline]['safe_quality_success'][rho]
                                    and not x[METHOD]['safe_quality_success'][rho] for x in selected)
                comparisons.append({'world_index': world, 'rho': rho, 'baseline': baseline,
                                    'directional_tolerance_only': new_only, 'baseline_only': baseline_only,
                                    'both_or_neither': 64 - new_only - baseline_only,
                                    'mcnemar_p_exact': str(exact_conditional_pvalue(new_only, baseline_only))})
        cells.append(cell)
    primary = [x for x in comparisons if x['baseline'] == 'joint_likelihood' and x['rho'] == '9/10']
    for row, adjusted in zip(primary, holm_adjust([F(x['mcnemar_p_exact']) for x in primary])):
        row['holm_development_reference'] = adjusted
    return {'cells': cells, 'paired_success_comparisons': comparisons,
            'inference_scope': 'Same-data development comparison; p values do not establish independent confirmation.'}


def run():
    started = time.perf_counter()
    calibration = read(CALIBRATION / 'result.json')
    public = public_model(read(OLD / 'public_model.json'))
    geometry = read(ROOT / 'outputs/radial_quantile_calibration/geometry.json')
    critical = validate_calibration(calibration, public, geometry)
    OUTPUT.mkdir(parents=True, exist_ok=False)
    rows = []
    saved_recommendations = 0
    try:
        margins = prepare_margins(public, geometry['h_exact'], critical)
        save(OUTPUT / 'protocol.json', {
            'statistical_source': OLD.relative_to(ROOT).as_posix(),
            'calibration_source': CALIBRATION.relative_to(ROOT).as_posix(),
            'new_method': METHOD, 'baselines': list(BASELINES), 'critical_upper_exact': str(critical),
            'calibration_samples': calibration['samples'], 'order_statistic': calibration['order_statistic'],
            'calibration_error_exact': calibration['calibration_error_exact'],
            'conditional_content_exact': calibration['conditional_content_exact'],
            'marginal_coverage_lower_exact': calibration['marginal_coverage_lower_exact'],
            'budget_per_method_per_replication': 3125, 'worlds': 3, 'replications_per_world': 64,
            'rhos': list(RHOS), 'capacity': 3, 'new_simulation_evaluations': 0,
            'raw_response_records_read': 0, 'sufficient_statistics_to_reuse': 192,
            'new_statistical_fits': 0, 'primary_quality_ratio': '9/10', 'primary_comparison_count': 3,
            'statistical_scope': SCOPE})
        joint = paired_index([x for x in read(OLD / 'results.json')
                              if x['method'] == 'full_domain' and x['budget'] == 3125])
        hemisphere = paired_index(read(HEMISPHERE / 'results.json'))
        setup_seconds = time.perf_counter() - started
        inference_seconds = evaluation_seconds = 0.
        risk_bounds_computed = 0
        for world in range(3):
            truth = None
            for replication in range(64):
                source = OLD / 'worlds' / f'world{world}' / 'statistics' / f'rep{replication:02d}_full_domain_n3125.json'
                statistics = read(source)
                if ((statistics['world_index'], statistics['replication'], statistics['budget'], statistics['method'])
                        != (world, replication, 3125, 'full_domain')
                        or statistics['prepared_identity'] != geometry['prepared_identity']
                        or statistics['public_identity'] != public.public_identity):
                    raise ValueError('Sufficient statistics do not match the paired fixed design')
                tick = time.perf_counter()
                recommendation = recommend_from_snapshot(public, snapshot(statistics), margins)
                elapsed = time.perf_counter() - tick
                inference_seconds += elapsed
                risk_bounds_computed += len(recommendation['upper_risk_grid'])
                recommendation.update(statistical_scope=SCOPE, method=METHOD, critical_upper_exact=str(critical))
                relative = f'recommendations/world{world}_rep{replication:02d}.json'
                save(OUTPUT / relative, recommendation | {
                    'world_index': world, 'replication': replication,
                    'statistics_source': source.relative_to(ROOT).as_posix(), 'inference_seconds': elapsed})
                saved_recommendations += 1
                # A decision is saved before evaluation; truth and old outcomes never enter the rule.
                tick = time.perf_counter()
                if truth is None:
                    truth = read(OLD / 'evaluation_inputs/geometry.json')['worlds'][world]
                outcome = evaluate(public, recommendation, truth)
                evaluation_seconds += time.perf_counter() - tick
                row = {'world_index': world, 'replication': replication, 'recommendation_path': relative,
                       METHOD: outcome,
                       'joint_likelihood': {key: joint[world, replication][key] for key in outcome},
                       'hemisphere': hemisphere[world, replication]['radial']}
                rows.append(row)
                save(OUTPUT / 'evaluations' / f'world{world}_rep{replication:02d}.json', row)
                if (replication + 1) % 16 == 0:
                    print(json.dumps({'world': world, 'replications_completed': replication + 1,
                                      'total_recommendations': len(rows), 'seconds': time.perf_counter() - started}), flush=True)
        summary = summarize(rows) | {
            'status': 'completed', 'new_method': METHOD, 'new_recommendations': saved_recommendations,
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
            'sufficient_statistics_reused': len(rows), 'new_statistical_fits': 0,
            'setup_seconds': setup_seconds, 'inference_seconds': inference_seconds,
            'evaluation_seconds': evaluation_seconds, 'total_seconds': time.perf_counter() - started,
            'actual_risk_bounds_computed': risk_bounds_computed, 'critical_upper_exact': str(critical),
            'calibration_samples': calibration['samples'], 'calibration_compute_seconds': calibration['compute_seconds'],
            'calibration_total_seconds': calibration['total_seconds'],
            'calibration_seconds_per_reused_run': calibration['total_seconds'] / len(rows),
            'statistical_scope': SCOPE}
        save(OUTPUT / 'results.json', rows)
        save(OUTPUT / 'summary.json', summary)
        print(json.dumps({key: summary[key] for key in ('status', 'new_recommendations', 'total_seconds', 'cells')},
                         ensure_ascii=False), flush=True)
    except Exception as error:
        save(OUTPUT / 'failure.json', {'exception': type(error).__name__, 'message': str(error),
            'saved_recommendations': saved_recommendations, 'completed_evaluations': len(rows),
            'seconds': time.perf_counter() - started})
        raise


if __name__ == '__main__':
    run()
