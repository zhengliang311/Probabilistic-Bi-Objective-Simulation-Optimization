"""Evaluate every distinct portfolio already recorded by the nine S searches."""
from fractions import Fraction as F

from .continuous_quality_bounds import _hv
from .run_predictive_validation_diagnostic import ROOT, read, save


def main():
    base = ROOT / 'outputs/quality_constrained_selection'
    selections = read(base / 'selection_summary.json')
    evaluated = read(base / 'summary.json')
    truths = {row['model_id']: row for row in
              read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    rows = []
    for selected, actual in zip(selections['models'], evaluated['models']):
        model = selected['model_id']
        public = read(ROOT / f'outputs/model_structure_panel/public/{model.split("_")[1]}.json.gz')
        objectives = [tuple(map(F, xy)) for xy in public['objectives']]
        truth = truths[model]
        feasible, optimum = set(truth['feasible_keys']), F(truth['optimum_lower_exact'])
        groups = {}
        for entry in selected['search_trace']:
            groups.setdefault(tuple(entry['optimizer_keys']), []).append(entry['k'])
        alternatives = []
        for keys, thresholds in groups.items():
            keep = [key for key in keys if key in feasible]
            value = _hv(objectives, keep)
            alternatives.append({'keys': list(keys), 'saved_search_thresholds': thresholds,
                'all_safe': set(keys) <= feasible, 'feasible_keys': keep,
                'quality_capacity_ratio_exact': str(value / optimum),
                'has_90_percent_quality_capacity': bool(keys) and value >= F(9, 10) * optimum})
        row = {'model_id': model,
            'current_has_90_percent_quality_capacity': actual['quality_constrained']['has_90_percent_quality_capacity'],
            'unique_saved_portfolios': len(alternatives),
            'best_saved_quality_capacity_ratio_exact': str(max(F(r['quality_capacity_ratio_exact']) for r in alternatives)),
            'has_90_percent_capacity_alternative': any(r['has_90_percent_quality_capacity'] for r in alternatives),
            'saved_portfolios': alternatives}
        rows.append(row)
    result = {'status': 'completed', 'models': rows,
        'models_with_saved_90_percent_capacity': sum(r['has_90_percent_capacity_alternative'] for r in rows),
        'currently_failing_models_with_saved_90_percent_capacity': sum(
            not r['current_has_90_percent_quality_capacity'] and r['has_90_percent_capacity_alternative'] for r in rows),
        'counts': {'saved_search_entries': sum(len(r['search_trace']) for r in selections['models']),
            'unique_saved_portfolios_evaluated': sum(r['unique_saved_portfolios'] for r in rows),
            'new_simulation_evaluations': 0, 'new_predictive_draws': 0, 'V_statistics_read': 0,
            'new_preselections': 0, 'new_validated_recommendations': 0},
        'scope': 'Post-result explanation using all portfolios already saved by the S-only searches. Truth is evaluation-only; these alternatives do not become algorithm outputs. This finite trace is not the complete threshold family.'}
    save(base / 'saved_search_capacity_diagnosis.json', result)


if __name__ == '__main__':
    main()
