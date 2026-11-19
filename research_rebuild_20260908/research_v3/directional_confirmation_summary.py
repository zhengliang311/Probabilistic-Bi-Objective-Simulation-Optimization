"""Complete paired summaries for fresh noise at a fixed calibrated constant."""
from __future__ import annotations

from fractions import Fraction as F
import math

from scipy.stats import beta

from .full_domain_budget_performance import RHOS, exact_conditional_pvalue, holm_adjust

METHODS = ('directional_tolerance', 'joint_likelihood')
PRIMARY_RHO = '9/10'


def binomial_interval(count, n, *, error=0.05):
    """Two-sided Clopper-Pearson interval, evaluated numerically by SciPy."""
    return [0.0 if count == 0 else float(beta.ppf(error / 2, count, n - count + 1)),
            1.0 if count == n else float(beta.ppf(1 - error / 2, count + 1, n - count))]


def rate(count, n):
    return {'count': count, 'replications': n, 'proportion_exact': str(F(count, n)),
            'pointwise_95_clopper_pearson_interval': binomial_interval(count, n)}


def moments(values):
    """Exact paired mean and squared standard error from sample variance."""
    values = tuple(F(x) for x in values)
    n = len(values)
    mean = sum(values, F(0)) / n
    variance_of_mean = sum(((x - mean) ** 2 for x in values), F(0)) / (n * (n - 1))
    return {'mean_exact': str(mean), 'standard_error_squared_exact': str(variance_of_mean),
            'standard_error': math.sqrt(float(variance_of_mean))}


def success_comparison(selected, rho):
    differences = [int(x[METHODS[0]]['safe_quality_success'][rho])
                   - int(x[METHODS[1]]['safe_quality_success'][rho]) for x in selected]
    plus, minus, n = differences.count(1), differences.count(-1), len(selected)
    both = sum(x[METHODS[0]]['safe_quality_success'][rho]
               and x[METHODS[1]]['safe_quality_success'][rho] for x in selected)
    # Joint coverage is at least 95% by Bonferroni; no independence of the
    # two discordant counts is assumed. This stays informative with zero counts.
    plus_interval = binomial_interval(plus, n, error=0.025)
    minus_interval = binomial_interval(minus, n, error=0.025)
    return {'rho': rho, 'directional_tolerance_only': plus, 'joint_likelihood_only': minus,
            'both_success': both, 'neither_success': n - plus - minus - both,
            'paired_success_difference': moments(differences),
            'pointwise_95_conservative_paired_difference_interval': [
                plus_interval[0] - minus_interval[1], plus_interval[1] - minus_interval[0]],
            'interval_construction': 'Bonferroni combination of two 97.5% Clopper-Pearson intervals for discordance probabilities.'}


def summarize(rows, replications):
    """Retain every outcome and refuse complete-case analysis after a failed run.

    Numerical abstentions represented by ordinary evaluator outcomes remain
    in all counts. A missing or explicitly failed execution must be preserved
    by the caller and cannot be converted to a smaller confirmation panel.
    """
    if type(replications) is not int or replications < 2:
        raise ValueError('At least two prespecified replications per world are required')
    rows = tuple(rows)
    expected = {(w, r) for w in range(3) for r in range(replications)}
    index = {(x['world_index'], x['replication']): x for x in rows}
    if len(rows) != 3 * replications or set(index) != expected:
        raise ValueError('Require the complete paired panel, with no missing or duplicate identities')
    if any(x.get('failure') is not None or x.get('status') == 'failed' for x in rows):
        raise ValueError('Failed executions must be preserved; no complete-case confirmation summary')
    cells, comparisons, primary = [], [], []
    for world in range(3):
        selected = [index[world, r] for r in range(replications)]
        cell = {'world_index': world, 'replications': replications, 'budget_per_method': 3125}
        for method in METHODS:
            outcomes = [x[method] for x in selected]
            cell[method] = {
                'unsafe': rate(sum(x['unsafe'] for x in outcomes), replications),
                'empty': rate(sum(x['empty'] for x in outcomes), replications),
                'safe_quality_success': {
                    rho: rate(sum(x['safe_quality_success'][rho] for x in outcomes), replications)
                    for rho in RHOS},
                'relative_hypervolume': moments(x['relative_hypervolume_exact'] for x in outcomes),
                'mean_accepted_count_exact': str(F(sum(x['accepted_count'] for x in outcomes), replications)),
                'numerical_abstention_count': sum(x.get('numerical_abstention', False) for x in outcomes),
                'empty_parameter_intersection_count': sum(x.get('empty_parameter_intersection', False) for x in outcomes),
                'ambiguous_numeric_designs_abstained': sum(x.get('ambiguous_numeric_designs_abstained', 0) for x in outcomes)}
        differences = [F(x[METHODS[0]]['relative_hypervolume_exact'])
                       - F(x[METHODS[1]]['relative_hypervolume_exact']) for x in selected]
        cell['paired_hypervolume'] = moments(differences) | {
            'improved': sum(x > 0 for x in differences), 'worsened': sum(x < 0 for x in differences),
            'unchanged': sum(x == 0 for x in differences),
            'worsened_replications': [r for r, x in enumerate(differences) if x < 0]}
        cells.append(cell)
        for rho in RHOS:
            comparison = {'world_index': world} | success_comparison(selected, rho)
            comparisons.append(comparison)
            if rho == PRIMARY_RHO:
                primary.append({'world_index': world, 'rho': rho,
                    'mcnemar_p_exact': str(exact_conditional_pvalue(
                        comparison['directional_tolerance_only'], comparison['joint_likelihood_only']))})
    for row, adjusted in zip(primary, holm_adjust([F(x['mcnemar_p_exact']) for x in primary], alpha=F(1, 20))):
        row['holm'] = adjusted
        row['directional_tolerance_net_improvement'] = (
            F(cells[row['world_index']]['directional_tolerance']['safe_quality_success'][PRIMARY_RHO]['proportion_exact'])
            > F(cells[row['world_index']]['joint_likelihood']['safe_quality_success'][PRIMARY_RHO]['proportion_exact']))
    return {'cells': cells, 'paired_success_comparisons': comparisons,
            'primary_tests': primary, 'primary_family_error_exact': '1/20',
            'primary_test_count': 3, 'completed_paired_replications': len(rows),
            'inference_scope': 'Independent new noise conditional on the fixed calibrated constant in the three prespecified Gaussian models; no claim of broader external validation.',
            'interval_scope': 'All reported confidence intervals are pointwise, not simultaneous across worlds or metrics. Binomial and paired difference interval endpoints are ordinary floating-point quantiles.',
            'secondary_scope': 'Quality ratios other than 9/10 are descriptive; only the three primary McNemar tests have Holm familywise adjustment.'}
