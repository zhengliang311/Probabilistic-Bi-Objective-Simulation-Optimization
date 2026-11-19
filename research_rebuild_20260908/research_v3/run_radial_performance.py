"""Paired development comparison on the saved N=3125 sufficient statistics."""
from __future__ import annotations

from fractions import Fraction as F
import json
from pathlib import Path
import time

from .radial_recommendation import prepare_margins, recommend_from_snapshot
from .run_regression_lr import public_model, snapshot, evaluate
from .full_domain_budget_performance import exact_conditional_pvalue, holm_adjust, RHOS

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT/'outputs/full_domain_budget_performance'
CALIBRATION = ROOT/'outputs/radial_quantile_calibration'
OUTPUT = ROOT/'outputs/radial_performance'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def summarize(rows):
    expected = {(w, r) for w in range(3) for r in range(64)}
    if len(rows) != 192 or {(x['world_index'], x['replication']) for x in rows} != expected:
        raise ValueError('The paired panel must contain all 192 distinct identities')
    cells, comparisons = [], []
    for world in range(3):
        selected = sorted((x for x in rows if x['world_index'] == world), key=lambda x: x['replication'])
        cell = {'world_index': world, 'replications': 64, 'budget_per_method': 3125}
        for method in ('radial', 'joint_likelihood'):
            outcomes = [x[method] for x in selected]
            ratios = [F(x['relative_hypervolume_exact']) for x in outcomes]
            cell[method] = {
                'unsafe_count': sum(x['unsafe'] for x in outcomes),
                'empty_count': sum(x['empty'] for x in outcomes),
                'safe_quality_success_counts': {rho: sum(x['safe_quality_success'][rho] for x in outcomes) for rho in RHOS},
                'mean_relative_hypervolume_exact': str(sum(ratios, F(0))/64),
                'mean_accepted_count': sum(x['accepted_count'] for x in outcomes)/64,
            }
        differences = [F(x['radial']['relative_hypervolume_exact']) - F(x['joint_likelihood']['relative_hypervolume_exact']) for x in selected]
        cell['paired_hypervolume'] = {
            'improved': sum(x > 0 for x in differences), 'worsened': sum(x < 0 for x in differences),
            'unchanged': sum(x == 0 for x in differences), 'mean_difference_exact': str(sum(differences,F(0))/64),
            'worsened_replications': [x['replication'] for x, d in zip(selected, differences) if d < 0],
        }
        cells.append(cell)
        for rho in RHOS:
            new_only = sum(x['radial']['safe_quality_success'][rho] and not x['joint_likelihood']['safe_quality_success'][rho] for x in selected)
            old_only = sum(x['joint_likelihood']['safe_quality_success'][rho] and not x['radial']['safe_quality_success'][rho] for x in selected)
            comparisons.append({'world_index': world, 'rho': rho, 'radial_only': new_only, 'joint_only': old_only,
                                'both_or_neither': 64-new_only-old_only,
                                'mcnemar_p_exact': str(exact_conditional_pvalue(new_only, old_only))})
    primary = [x for x in comparisons if x['rho'] == '9/10']
    for row, adjusted in zip(primary, holm_adjust([F(x['mcnemar_p_exact']) for x in primary])):
        row['holm_development_reference'] = adjusted
    return {'cells': cells, 'paired_success_comparisons': comparisons,
            'inference_scope': 'Same-data development comparison; p values do not establish independent confirmation.'}


def run(*, calibration_directory=CALIBRATION, output=OUTPUT,
        validation_file=ROOT/'reviews/radial_quantile_output_independent_audit.json'):
    # These checks decide whether the statistically valid calibration may be used.
    check = read(validation_file)
    if not check['status'].startswith('passed'):
        raise ValueError('Radial probability validation did not pass')
    old_check = read(ROOT/'reviews/full_domain_budget_output_independent_audit.json')
    if old_check['status'] != 'passed':
        raise ValueError('Saved sufficient statistics have no completed prior validation')
    calibration = read(calibration_directory/'result.json')
    predecessor_seconds = 0.
    if 'previous_radial_upper_exact' in calibration:
        predecessor = read(CALIBRATION/'result.json')
        if predecessor['final_upper_exact'] != calibration['previous_radial_upper_exact']:
            raise ValueError('Predecessor calibration does not match the reused upper endpoint')
        predecessor_seconds = predecessor['compute_seconds']
    if check['critical_upper_exact'] != calibration['final_upper_exact']:
        raise ValueError('The numerical validation refers to another critical value')
    if not calibration['valid_upper_bound_preserved'] or calibration['failure'] is not None:
        raise ValueError('No valid numerical critical upper endpoint')
    cdf = list(map(F, calibration['final_bracket']['upper_cdf_interval']))
    if not F(19,20) <= cdf[0] <= cdf[1] <= 1:
        raise ValueError('Upper endpoint does not establish 95% coverage')
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    rows = []
    try:
        public = public_model(read(OLD/'public_model.json'))
        geometry = read(ROOT/calibration['geometry_source'] if 'geometry_source' in calibration else calibration_directory/'geometry.json')
        if geometry['public_identity'] != public.public_identity or geometry['degrees'] != 3119:
            raise ValueError('Calibration and data use different fixed designs')
        critical = F(calibration['final_upper_exact'])
        margins = prepare_margins(public, geometry['h_exact'], critical)
        save(output/'protocol.json', {
            'statistical_source': str(OLD.relative_to(ROOT)), 'calibration_source': str(calibration_directory.relative_to(ROOT)),
            'new_method': calibration.get('distribution', 'chi6_radial'),
            'critical_upper_exact': str(critical), 'budget_per_method_per_replication': 3125,
            'worlds': 3, 'replications_per_world': 64, 'rhos': list(RHOS), 'capacity': 3,
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
            'sufficient_statistics_to_reuse': 192, 'new_statistical_fits': 0,
            'primary_quality_ratio': '9/10', 'primary_comparison_count': 3,
            'inference_scope': 'Fixed Gaussian model; same-data development evaluation.'})
        old_rows = [x for x in read(OLD/'results.json') if x['method'] == 'full_domain' and x['budget'] == 3125]
        baseline = {(x['world_index'], x['replication']): x for x in old_rows}
        expected = {(w,r) for w in range(3) for r in range(64)}
        if len(old_rows) != 192 or set(baseline) != expected:
            raise ValueError('The baseline does not contain the complete paired panel')
        setup_seconds = time.perf_counter()-started
        inference_seconds = evaluation_seconds = 0.
        risk_bounds_computed = 0
        for world in range(3):
            truth = None
            for replication in range(64):
                source = OLD/'worlds'/f'world{world}'/'statistics'/f'rep{replication:02d}_full_domain_n3125.json'
                statistics = read(source)
                if (statistics['world_index'], statistics['replication'], statistics['budget'], statistics['method']) != (world, replication, 3125, 'full_domain'):
                    raise ValueError('Sufficient-statistic pairing mismatch')
                if statistics['prepared_identity'] != geometry['prepared_identity']:
                    raise ValueError('Sufficient statistics belong to another sampling design')
                tick = time.perf_counter()
                recommendation = recommend_from_snapshot(public, snapshot(statistics), margins)
                risk_bounds_computed += len(recommendation['upper_risk_grid'])
                elapsed = time.perf_counter()-tick
                inference_seconds += elapsed
                relative = f'recommendations/world{world}_rep{replication:02d}.json'
                save(output/relative, recommendation | {'world_index': world, 'replication': replication,
                    'statistics_source': source.relative_to(ROOT).as_posix(), 'inference_seconds': elapsed})
                # The numerical rule receives no evaluation truth or old recommendation.
                if truth is None:
                    truth = read(OLD/'evaluation_inputs/geometry.json')['worlds'][world]
                tick = time.perf_counter()
                outcome = evaluate(public, recommendation, truth)
                evaluation_seconds += time.perf_counter()-tick
                row = {'world_index': world, 'replication': replication, 'recommendation_path': relative,
                       'radial': outcome, 'joint_likelihood': {key: baseline[world,replication][key] for key in outcome}}
                rows.append(row)
                save(output/'evaluations'/f'world{world}_rep{replication:02d}.json', row)
                if (replication+1) % 16 == 0:
                    print(json.dumps({'world': world, 'replications_completed': replication+1,
                                      'total_recommendations': len(rows), 'seconds': time.perf_counter()-started}), flush=True)
        summary = summarize(rows) | {'status': 'completed', 'new_recommendations': len(rows),
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'sufficient_statistics_reused': len(rows),
            'new_statistical_fits': 0, 'setup_seconds': setup_seconds, 'inference_seconds': inference_seconds,
            'actual_risk_bounds_computed': risk_bounds_computed,
            'evaluation_seconds': evaluation_seconds, 'total_seconds': time.perf_counter()-started,
            'new_method': calibration.get('distribution', 'chi6_radial'),
            'calibration_seconds_current': calibration['compute_seconds'],
            'predecessor_calibration_seconds': predecessor_seconds,
            'calibration_seconds_unamortized': calibration['compute_seconds']+predecessor_seconds,
            'calibration_seconds_per_reused_run': (calibration['compute_seconds']+predecessor_seconds)/len(rows)}
        save(output/'results.json', rows)
        save(output/'summary.json', summary)
        print(json.dumps({key: summary[key] for key in ('status','new_recommendations','total_seconds','cells')}, ensure_ascii=False), flush=True)
    except Exception as error:
        save(output/'failure.json', {'exception': type(error).__name__, 'message': str(error),
            'completed_recommendations': len(rows), 'seconds': time.perf_counter()-started})
        raise


if __name__ == '__main__':
    run()
