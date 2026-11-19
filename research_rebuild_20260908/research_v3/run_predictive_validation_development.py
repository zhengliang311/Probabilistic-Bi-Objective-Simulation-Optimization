"""Validate saved S-only portfolios, then evaluate the existing paired panel."""
import argparse
from decimal import Decimal
from fractions import Fraction as F
import time

from .certified_numeric import Interval as I
from .directional_confirmation_summary import moments
from .run_predictive_validation_diagnostic import ROOT, MODELS, read, save
from .run_split_validation_development import load_context, evaluate_subset
from .split_validation_recommendation import validate_portfolio

OUTPUT = ROOT / 'outputs/predictive_validation_development'
SOURCE = ROOT / 'outputs/split_validation_development/models'
BASELINES = ('split_validation', 'directional_tolerance', 'joint_likelihood')
METHOD = 'predictive_validation'
RHOS = ('1/2', '4/5', '9/10', '1')


def prepare():
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT / 'protocol.json', {
        'model_ids': list(MODELS), 'replications_per_model': 32,
        'selection_draws_per_path': 2048, 'capacity': 3,
        'rep00': 'Reuse the nine saved diagnostic selections without any new draws',
        'remaining_selection_seed_rule': '[20260923,30,model_index,0,replication]',
        'selection_rule': 'Shared working-predictive validation draws; exact marginal-gain HV greedy over all 3125 designs',
        'selection_inputs': 'Saved S statistics and public geometry/factors only',
        'selection_size': 782, 'validation_size': 2343,
        'selection_degrees': 776, 'validation_degrees': 2337,
        'validation_rule': 'Persist all 288 selections before reading saved V statistics; validate only P with the unchanged interval m_V; delete without replacement',
        'physical_chance_level': '9/10', 'statistical_safety_level': '19/20',
        'primary_quality_ratio': '9/10', 'quality_ratios': list(RHOS),
        'primary_baseline': 'directional_tolerance', 'other_baselines': ['split_validation', 'joint_likelihood'],
        'budget_per_method': 3125, 'planned_new_selection_draws': 279 * 2048,
        'planned_new_selection_risk_calculations': 279 * 2048 * 3125,
        'reused_diagnostic_selections': 9, 'planned_saved_validation_snapshots': 288,
        'planned_validated_recommendations': 288,
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
        'scope': 'Fixed candidate on reused development paths; no independent confirmation or random-stream selection from actual outcomes.'})


def validate():
    summary = read(OUTPUT / 'selection_summary.json')
    if summary['status'] != 'completed' or summary['completed_paths'] != 288:
        raise ValueError('All 288 S-only selections must be saved before any V statistics are read')
    selections = []
    for index, model in enumerate(MODELS):
        for replication in range(32):
            directory = OUTPUT / 'models' / model / f'rep{replication:02d}'
            selection = read(directory / 'selection.json')
            identity = {'model_id': model, 'model_index': index, 'replication': replication}
            if any(selection[k] != v for k, v in identity.items()):
                raise ValueError('Selection identity does not match its paired path')
            selections.append((identity, directory, selection))
    start = time.perf_counter()
    risk_count = 0
    for identity, directory, selection in selections:
        public, _, margins = load_context(identity['model_id'].split('_')[1])
        source = SOURCE / identity['model_id'] / f"rep{identity['replication']:02d}" / 'recommendation.json'
        saved = read(source)
        if any(saved[k] != v for k, v in identity.items()) or saved['degrees'] != 2337:
            raise ValueError('Saved V statistics do not match the selected paired path')
        stats = saved['statistics']
        interval = lambda pair: I(*(Decimal(v) for v in pair))
        snapshot = {'coefficient_intervals': tuple(map(interval, stats['coefficient_estimate_intervals'])),
                    'sse': interval(stats['sse_interval'])}
        rec = validate_portfolio(public, snapshot, margins, selection['selected_keys'])
        save(directory / 'recommendation.json', dict(identity, **rec,
             source_validation_statistics=source.relative_to(ROOT).as_posix()))
        risk_count += rec['risk_evaluations']
    counts = {'saved_validation_snapshots_read': 288, 'new_validated_recommendations': 288,
              'validation_risk_calculations': risk_count, 'new_simulation_evaluations': 0,
              'raw_response_records_read': 0, 'statistical_fits': 0,
              'seconds': time.perf_counter() - start}
    save(OUTPUT / 'validation_summary.json', {'status': 'completed', 'completed_paths': 288, 'counts': counts})


def aggregate(rows):
    methods = {}
    comparisons = {}
    for method in (METHOD, *BASELINES):
        outcomes = [row[method] for row in rows]
        methods[method] = {'unsafe': sum(o['unsafe'] for o in outcomes),
            'empty': sum(o['empty'] for o in outcomes),
            'success_counts': {rho: sum(o['safe_quality_success'][rho] for o in outcomes) for rho in RHOS},
            'relative_hypervolume': moments(o['relative_hypervolume_exact'] for o in outcomes)}
    for baseline in BASELINES:
        differences = [F(row[METHOD]['relative_hypervolume_exact']) - F(row[baseline]['relative_hypervolume_exact']) for row in rows]
        comparisons[baseline] = {'relative_hypervolume_difference': moments(differences),
            'improved': sum(d > 0 for d in differences), 'worsened': sum(d < 0 for d in differences),
            'unchanged': sum(d == 0 for d in differences),
            'new_only_success': sum(row[METHOD]['safe_quality_success']['9/10'] and not row[baseline]['safe_quality_success']['9/10'] for row in rows),
            'baseline_only_success': sum(row[baseline]['safe_quality_success']['9/10'] and not row[METHOD]['safe_quality_success']['9/10'] for row in rows)}
    return {'paths': len(rows), 'methods': methods, 'comparisons': comparisons,
        'selected_points': sum(row['selected_points'] for row in rows),
        'retained_points': sum(row['retained_points'] for row in rows),
        'preselection_quality_success': sum(row['preselection']['safe_quality_success']['9/10'] for row in rows),
        'preselection_unsafe': sum(row['preselection']['unsafe'] for row in rows),
        'qualified_preselection_lost': sum(row['preselection']['safe_quality_success']['9/10'] and not row[METHOD]['safe_quality_success']['9/10'] for row in rows),
        'numerically_ambiguous_points': sum(row[METHOD]['ambiguous_numeric_designs_abstained'] for row in rows)}


def evaluate():
    validation = read(OUTPUT / 'validation_summary.json')
    if validation['status'] != 'completed' or validation['completed_paths'] != 288:
        raise ValueError('All actual recommendations must precede truth evaluation')
    truths = {w['model_id']: w for w in read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    start = time.perf_counter()
    rows = []
    for index, model in enumerate(MODELS):
        public, _, _ = load_context(model.split('_')[1])
        for replication in range(32):
            directory = OUTPUT / 'models' / model / f'rep{replication:02d}'
            rec = read(directory / 'recommendation.json')
            old = read(SOURCE / model / f'rep{replication:02d}' / 'evaluation.json')
            identity = {'model_id': model, 'model_index': index, 'replication': replication}
            if any(old[k] != v or rec[k] != v for k, v in identity.items()) or old['status'] != 'completed':
                raise ValueError('Paired evaluation identity is inconsistent')
            outcome = evaluate_subset(public, rec, truths[model])
            pre = dict(rec, recommended_keys=rec['selected_keys'], accepted_keys=rec['selected_keys'],
                       numerical_abstention=False, ambiguous_numeric_designs_abstained=0)
            row = dict(identity, status='completed', **{METHOD: outcome},
                       **{method: old[method] for method in BASELINES},
                       preselection=evaluate_subset(public, pre, truths[model]),
                       selected_points=len(rec['selected_keys']), retained_points=len(rec['recommended_keys']))
            save(directory / 'evaluation.json', row)
            rows.append(row)
    result = {'status': 'completed', 'completed_paths': len(rows),
              'cells': [dict(model_id=model, **aggregate([row for row in rows if row['model_id'] == model])) for model in MODELS],
              'totals': aggregate(rows), 'selection_counts': read(OUTPUT / 'selection_summary.json')['counts'],
              'validation_counts': validation['counts'], 'evaluation_seconds': time.perf_counter() - start,
              'scope': 'Reused development evidence; pooled counts describe this heterogeneous fixed panel, not a population success probability.'}
    save(OUTPUT / 'summary.json', result)
    for cell in result['cells']:
        print(cell['model_id'], {m: cell['methods'][m]['success_counts']['9/10'] for m in (METHOD, *BASELINES)}, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'validate', 'evaluate'))
    {'prepare': prepare, 'validate': validate, 'evaluate': evaluate}[parser.parse_args().action]()
