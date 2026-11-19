"""Public-geometry calibration, followed by paired fixed-portfolio power."""
import argparse
from fractions import Fraction as F
import time

import numpy as np

from .fixed_portfolio_joint_calibration import fixed_parameters, calibrate, margin_intervals
from .fixed_portfolio_validation_power import draw_validation_statistics, outcome_counts
from .predictive_validation_selection import acceptance
from .run_fixed_portfolio_validation_power import public_context
from .run_predictive_validation_diagnostic import ROOT, MODELS, read, save, sample_summary

SOURCE = ROOT / 'outputs/fixed_portfolio_validation_power'
OUTPUT = ROOT / 'outputs/fixed_portfolio_joint_validation'
POWER_DRAWS = 65536


def prepare():
    source = read(SOURCE / 'inputs.json')
    if (source['status'] != 'all_nine_fixed_witnesses_verified'
            or [row['model_id'] for row in source['models']] != list(MODELS)):
        raise ValueError('Require the previously fixed nine portfolios')
    rows = []
    for index, item in enumerate(source['models']):
        public, design, factors = public_context(item['model_id'].split('_')[1])
        keys = item['keys']
        phi = [[F(x) for x in public['features'][k]] for k in keys]
        covariance = [[F(x) for x in line] for line in design['validation_inverse_exact']]
        h = [sum((p[i] * covariance[i][j] * p[j] for i in range(6) for j in range(6)), F(0)) for p in phi]
        rows.append({'model_id': item['model_id'], 'model_index': index, 'keys': keys,
            'features_exact': [list(map(str, p)) for p in phi],
            'validation_inverse_exact': [list(map(str, line)) for line in covariance],
            'h_validation_exact': list(map(str, h)),
            'scales_exact': [public['scales'][k] for k in keys],
            'old_margin_upper_exact': [str(F(factors[k]['validation_factor_interval'][1])) for k in keys],
            'calibration_seed_entropy': [20260923, 33, index, 0]})
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT / 'protocol.json', dict(fixed_parameters(), model_ids=list(MODELS),
        power_draws_per_model=POWER_DRAWS, budget_per_method=3125, validation_observations=2343,
        validation_degrees=2337, capacity=3, quality_ratio_exact='9/10',
        calibration_family_error_exact='1/1000',
        seed_rule='[20260923,33,model_index,stage]; stage 0 calibration, stage 1 power',
        draw_order='First all Q chi-square(2337), then all row-major six-dimensional standard Gaussian Z',
        sequence='All nine public-geometry calibrations are saved before power reads true parameters',
        comparison='Use the joint rule on every point, without fallback or mixing; pair both rules on identical new power draws',
        scope='Fixed oracle-portfolio validation mechanism; not an algorithm selection experiment or independent algorithm confirmation'))
    save(OUTPUT / 'calibration_inputs.json', {'models': rows,
        'scope': 'Fixed portfolio indices and public geometry only; no mean coefficients, global variance or quality reference'})


def calibrate_all():
    protocol = read(OUTPUT / 'protocol.json')
    if any(protocol[key] != value for key, value in fixed_parameters().items()):
        raise ValueError('Fixed calibration parameters differ')
    results = []
    for item in read(OUTPUT / 'calibration_inputs.json')['models']:
        directory = OUTPUT / 'models' / item['model_id']
        directory.mkdir(parents=True, exist_ok=False)
        result = calibrate(item['validation_inverse_exact'], item['features_exact'],
                           item['h_validation_exact'], item['scales_exact'], item['calibration_seed_entropy'])
        margins = margin_intervals(item['scales_exact'], item['h_validation_exact'], result['critical_upper_exact'])
        differences = [F(value.hi) - F(old) for value, old in zip(margins, item['old_margin_upper_exact'])]
        result.update(model_id=item['model_id'], model_index=item['model_index'], keys=item['keys'],
            new_margin_intervals=[[str(value.lo), str(value.hi)] for value in margins],
            old_margin_upper_exact=item['old_margin_upper_exact'],
            margin_upper_differences_exact=list(map(str, differences)),
            tightened_points=sum(value < 0 for value in differences),
            loosened_points=sum(value > 0 for value in differences),
            unchanged_points=sum(value == 0 for value in differences))
        save(directory / 'calibration.json', result)
        results.append(result)
        print(item['model_id'], 'critical', float(F(result['critical_upper_exact'])),
              'tightened', result['tightened_points'], 'loosened', result['loosened_points'], flush=True)
    counts = {key: sum(result['counts'][key] for result in results) for key in results[0]['counts']}
    save(OUTPUT / 'calibration_summary.json', {'status': 'completed', 'completed_models': len(results),
        'models': results, 'counts': counts,
        'coverage_scope': 'For each fixed P, at least 0.95 future-data coverage including independent calibration randomness; with calibration probability at least 0.999 all nine contents are at least 8550/8999'})


def paired_power(item, calibration):
    start = time.perf_counter()
    vector = lambda values: np.array([float(F(value)) for value in values])
    matrix = lambda values: np.array([[float(F(value)) for value in row] for row in values])
    seed = [20260923, 33, item['model_index'], 1]
    beta, sigmahat = draw_validation_statistics(vector(item['beta_true_exact']),
        float(F(item['variance_true_exact'])), matrix(item['validation_inverse_exact']), POWER_DRAWS, seed)
    phi, offsets = matrix(item['features_exact']), vector(item['offsets_exact'])
    new_margin = vector([pair[1] for pair in calibration['new_margin_intervals']])
    old_margin = vector(item['validation_margin_upper_exact'])
    new_accept = acceptance(phi, offsets, new_margin, beta, sigmahat)
    old_accept = acceptance(phi, offsets, old_margin, beta, sigmahat)
    arguments = (item['objectives_exact'], F(item['true_optimum_exact']))
    new = outcome_counts(arguments[0], new_accept, arguments[1])
    old = outcome_counts(arguments[0], old_accept, arguments[1])
    weights = 1 << np.arange(len(item['keys']), dtype=np.int64)
    new_mask, old_mask = new_accept @ weights, old_accept @ weights
    difference = np.isin(new_mask, new['quality_patterns']).astype(np.int64) - np.isin(old_mask, old['quality_patterns'])
    number_of_patterns = 1 << len(item['keys'])
    joint_counts = np.bincount(new_mask * number_of_patterns + old_mask,
        minlength=number_of_patterns ** 2).reshape(number_of_patterns, number_of_patterns)
    return {'model_id': item['model_id'], 'model_index': item['model_index'], 'keys': item['keys'],
        'status': 'completed', 'seed_entropy': seed, 'draws': POWER_DRAWS,
        'new': new, 'old': old,
        'new_quality_probability_exact': str(F(new['quality_count'], POWER_DRAWS)),
        'old_quality_probability_exact': str(F(old['quality_count'], POWER_DRAWS)),
        'paired_quality_difference': sample_summary(difference, 1),
        'new_only_quality_success': int(np.count_nonzero(difference == 1)),
        'old_only_quality_success': int(np.count_nonzero(difference == -1)),
        'paired_acceptance_pattern_counts_new_by_old': joint_counts.tolist(),
        'counts': {'power_statistic_draws': POWER_DRAWS, 'chi_square_draws': POWER_DRAWS,
            'standard_normal_scalar_draws': 6 * POWER_DRAWS,
            'new_rule_risk_calculations': int(new_accept.size), 'old_rule_risk_calculations': int(old_accept.size),
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
            'new_algorithm_selections': 0, 'new_validated_recommendations': 0,
            'seconds': time.perf_counter() - start}}


def evaluate():
    calibrations = read(OUTPUT / 'calibration_summary.json')
    if (calibrations['status'] != 'completed' or calibrations['completed_models'] != 9
            or [row['model_id'] for row in calibrations['models']] != list(MODELS)):
        raise ValueError('All nine fixed calibrations must be saved before power evaluation')
    # The true parameters enter only this fixed-portfolio power calculation.
    inputs = read(SOURCE / 'inputs.json')['models']
    results = []
    for item, calibration in zip(inputs, calibrations['models']):
        if ((item['model_id'], item['model_index'], item['keys']) !=
                (calibration['model_id'], calibration['model_index'], calibration['keys'])
                or item['validation_margin_upper_exact'] != calibration['old_margin_upper_exact']):
            raise ValueError('The paired portfolio or old rule differs')
        result = paired_power(item, calibration)
        save(OUTPUT / 'models' / item['model_id'] / 'power.json', result)
        results.append(result)
        print(item['model_id'], 'old/new', result['old']['quality_count'], result['new']['quality_count'],
              'paired', result['paired_quality_difference'], flush=True)
    counts = {key: sum(result['counts'][key] for result in results) for key in results[0]['counts']}
    save(OUTPUT / 'summary.json', {'status': 'completed', 'models': results,
        'calibration_counts': calibrations['counts'], 'power_counts': counts,
        'total_tightened_points': sum(row['tightened_points'] for row in calibrations['models']),
        'total_loosened_points': sum(row['loosened_points'] for row in calibrations['models']),
        'scope': 'Nine fixed oracle portfolios on independent paired power samples; Monte Carlo errors condition on the saved calibration outcomes, not independent algorithm confirmation',
        'numeric_scope': 'Outward calibration bounds conditional on generated machine samples; power uses binary64 acceptance with exact HV and paired moments'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'calibrate', 'evaluate'))
    {'prepare': prepare, 'calibrate': calibrate_all, 'evaluate': evaluate}[parser.parse_args().action]()
