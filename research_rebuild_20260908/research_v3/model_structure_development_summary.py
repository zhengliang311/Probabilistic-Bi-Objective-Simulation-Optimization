"""Complete paired development summaries across nine fixed public models."""
from fractions import Fraction as F

from .directional_confirmation_summary import METHODS, PRIMARY_RHO, moments, rate, success_comparison
from .full_domain_budget_performance import RHOS


def summarize(rows, model_ids, replications=32):
    """Retain unsafe, empty and numerical-abstention outcomes in every denominator.

    An incomplete or failed execution panel is rejected, never reduced to its
    successful subset. The caller retains its records for resolving the failure.
    """
    model_ids, rows = tuple(model_ids), tuple(rows)
    if (len(model_ids) != 9 or any(type(model) is not str or not model for model in model_ids)
            or len(set(model_ids)) != 9):
        raise ValueError('Require nine distinct prespecified model identifiers')
    if type(replications) is not int or replications < 2:
        raise ValueError('Require at least two prespecified replications per model')
    expected = {(model, r) for model in model_ids for r in range(replications)}
    if any(type(row.get('replication')) is not int for row in rows):
        raise ValueError('Require the complete paired panel with integer replication identities')
    index = {(row.get('model_id'), row['replication']): row for row in rows}
    if len(rows) != len(expected) or set(index) != expected:
        raise ValueError('Require the complete paired panel without missing or duplicate identities')
    if any(row.get('failure') is not None or row.get('status') != 'completed' for row in rows):
        raise ValueError('Failed or incomplete executions must be preserved; no complete-case summary')
    cells, comparisons, primary = [], [], []
    for model in model_ids:
        selected = [index[model, r] for r in range(replications)]
        cell = {'model_id': model, 'replications': replications, 'budget_per_method': 3125}
        for method in METHODS:
            outcomes = [row[method] for row in selected]
            cell[method] = {
                'unsafe': rate(sum(row['unsafe'] for row in outcomes), replications),
                'empty': rate(sum(row['empty'] for row in outcomes), replications),
                'safe_quality_success': {
                    rho: rate(sum(row['safe_quality_success'][rho] for row in outcomes), replications)
                    for rho in RHOS},
                'relative_hypervolume': moments(row['relative_hypervolume_exact'] for row in outcomes),
                'mean_accepted_count_exact': str(F(sum(row['accepted_count'] for row in outcomes), replications)),
                'numerical_abstention_count': sum(row.get('numerical_abstention', False) for row in outcomes),
                'empty_parameter_intersection_count': sum(row.get('empty_parameter_intersection', False) for row in outcomes),
                'ambiguous_numeric_designs_abstained': sum(row.get('ambiguous_numeric_designs_abstained', 0) for row in outcomes)}
        differences = [F(row[METHODS[0]]['relative_hypervolume_exact'])
                       - F(row[METHODS[1]]['relative_hypervolume_exact']) for row in selected]
        cell['paired_hypervolume'] = moments(differences) | {
            'improved': sum(value > 0 for value in differences),
            'worsened': sum(value < 0 for value in differences),
            'unchanged': sum(value == 0 for value in differences),
            'worsened_replications': [r for r, value in enumerate(differences) if value < 0]}
        cells.append(cell)
        for rho in RHOS:
            comparison = {'model_id': model} | success_comparison(selected, rho)
            comparisons.append(comparison)
            if rho == PRIMARY_RHO:
                primary.append(comparison)
    return {'status': 'completed_development_summary', 'model_ids': list(model_ids),
            'model_count': len(model_ids), 'replications_per_model': replications,
            'completed_paired_replications': len(rows), 'cells': cells,
            'paired_success_comparisons': comparisons, 'primary_comparisons': primary,
            'inference_scope': 'Development comparison on nine fixed Gaussian models; used to assess model-structure sensitivity, not independent confirmation of a broadly applicable improvement.',
            'interval_scope': 'All confidence intervals are pointwise, not simultaneous across models or metrics. Conservative paired-success intervals combine two 97.5% Clopper-Pearson intervals by Bonferroni; endpoints are ordinary numerical quantiles.'}
