"""Describe saved acceptance patterns and public mean-error correlations."""
from fractions import Fraction as F

import numpy as np

from research_v3.run_predictive_validation_diagnostic import ROOT, read, save


def run():
    directory = ROOT / 'outputs/fixed_portfolio_validation_power'
    inputs = read(directory / 'inputs.json')['models']
    outputs = read(directory / 'summary.json')['models']
    rows = []
    for item, result in zip(inputs, outputs):
        assert item['model_id'] == result['model_id']
        phi = np.array([[float(F(x)) for x in row] for row in item['features_exact']])
        covariance = np.array([[float(F(x)) for x in row] for row in item['validation_inverse_exact']])
        mean_covariance = phi @ covariance @ phi.T
        errors = np.sqrt(mean_covariance.diagonal())
        correlation = mean_covariance / errors[:, None] / errors[None, :]
        counts, n = result['acceptance_pattern_counts'], result['draws']
        marginal = [F(sum(count for mask, count in enumerate(counts) if mask & (1 << j)), n) for j in range(len(phi))]
        product = F(1)
        for probability in marginal:
            product *= probability
        proper_quality = max(map(F, result['pattern_hv_exact'][:-1])) / F(item['true_optimum_exact'])
        rows.append({'model_id': item['model_id'], 'keys': item['keys'],
            'mean_estimation_error_correlation': correlation.tolist(),
            'marginal_acceptance_probability_exact': list(map(str, marginal)),
            'product_of_marginals_exact': str(product),
            'joint_all_retained_probability_exact': result['all_retained_probability_exact'],
            'best_proper_subset_quality_ratio_exact': str(proper_quality),
            'all_three_required_for_quality': result['quality_patterns'] == [7]})
    result = {'models': rows, 'new_random_draws': 0, 'new_simulation_evaluations': 0,
              'scope': 'Description of the nine fixed portfolios; the product of marginal probabilities is not their joint probability and is not used by the method.'}
    save(directory / 'geometry_and_deletion_summary.json', result)
    print([(row['model_id'], float(F(row['best_proper_subset_quality_ratio_exact']))) for row in rows])


if __name__ == '__main__':
    run()
