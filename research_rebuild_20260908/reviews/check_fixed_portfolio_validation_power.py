"""Independent fixed-witness inputs and Q/Z power replay, without responses."""
from fractions import Fraction as F
from math import lcm
import json
import sys
import numpy as np
from scipy.optimize import brentq
from scipy.stats import binom

from check_predictive_validation_diagnostic import ROOT, read, strip_area

OUTPUT = ROOT / 'outputs/fixed_portfolio_validation_power'


def inputs():
    panel = ROOT / 'outputs/model_structure_panel'
    margins = read(panel / 'quality_margin_diagnosis.json')
    definitions = read(panel / 'model_definitions.json')
    truths = {row['model_id']: row for row in read(panel / 'evaluation_inputs/truths.json')['worlds']}
    gradients = {row['id']: list(map(F, row['coefficients_exact'])) for row in definitions['gradients']}
    assert F(definitions['true_variance_multiplier_exact']) == 1
    result = []
    for index, model in enumerate(definitions['models']):
        model_id, scale = model['id'], model['scale_id']
        assert model_id == f'g{index // 3}_s{index % 3}'
        public = read(panel / 'public' / (scale + '.json.gz'))
        geometry = read(ROOT / f'outputs/split_validation_geometry/{scale}_geometry.json.gz')
        factors = read(ROOT / f'outputs/split_validation_geometry/{scale}_factors.json.gz')['rows']
        assert len(geometry['validation_keys']) == 2343 and geometry['validation_degrees'] == 2337
        assert [row['key'] for row in factors] == list(range(3125))
        chosen_model = next(row for row in margins['models'] if row['model_id'] == model_id)
        witness = next(row for row in chosen_model['physical_risk_margin_curve'] if F(row['physical_risk_margin_exact']) == F(1, 25))
        keys = witness['lower_optimizer_keys']
        assert keys == witness['upper_optimizer_keys'] and len(keys) == len(set(keys)) == 3
        truth = truths[model_id]
        assert not truth['uncertain_keys'] and set(keys) <= set(truth['feasible_keys'])
        assert truth['optimum_lower_exact'] == truth['optimum_upper_exact']
        assert F(truth['true_variance_multiplier_exact']) == 1
        optimum = F(truth['optimum_lower_exact'])
        features = [[F(v) for v in public['features'][key]] for key in keys]
        beta = gradients[model['gradient_id']]
        means = [F(public['offsets'][key]) + sum((x * b for x, b in zip(phi, beta)), F(0)) for key, phi in zip(keys, features)]
        z_lo, z_hi = map(F, truth['z_interval'])
        risk_bounds = [(mu + z_lo * F(public['scales'][key]), mu + z_hi * F(public['scales'][key])) for key, mu in zip(keys, means)]
        assert all(hi <= -F(1, 25) for lo, hi in risk_bounds)
        objectives = [[F(v) for v in public['objectives'][key]] for key in keys]
        unit = lcm(*(v.denominator for row in objectives for v in row))
        coords = [[int(v * unit) for v in row] for row in objectives]
        areas = [strip_area(coords, [j for j in range(3) if mask & (1 << j)], unit) for mask in range(8)]
        full_hv = F(areas[7], unit * unit)
        assert full_hv == F(witness['optimum_hypervolume']['lower_exact'])
        assert full_hv / optimum == F(witness['retained_optimum_ratio']['lower_exact']) >= F(9, 10)
        good_masks = [mask for mask, area in enumerate(areas) if F(area, unit * unit) >= F(9, 10) * optimum]
        result.append({'model_id': model_id, 'model_index': index, 'keys': keys,
            'features': np.array(features, dtype=float), 'means': np.array(means, dtype=float),
            'beta': beta, 'optimum': optimum,
            'covariance': np.array([[float(F(v)) for v in row] for row in geometry['validation_inverse_exact']]),
            'validation_factors': np.array([float(F(factors[key]['validation_factor_interval'][1])) for key in keys]),
            'areas': np.array(areas, dtype=np.int64), 'area_denominator': unit * unit,
            'good_masks': good_masks,
            'facts': {'model_id': model_id, 'keys': keys, 'true_feasible': True,
                      'physical_risk_upper_exact': [str(hi) for lo, hi in risk_bounds],
                      'full_hypervolume_exact': str(full_hv), 'relative_hypervolume_exact': str(full_hv / optimum),
                      'quality_passing_acceptance_masks': good_masks}})
    return result


def independent_cp(count, total, error):
    """Invert the two binomial tails, independently of beta-quantile code."""
    tail = error / 2
    lower = 0.0 if count == 0 else brentq(lambda p: binom.sf(count - 1, total, p) - tail, 0.0, 1.0, xtol=5e-15)
    upper = 1.0 if count == total else brentq(lambda p: binom.cdf(count, total, p) - tail, 0.0, 1.0, xtol=5e-15)
    return [lower, upper]


def replay():
    summary = read(OUTPUT / 'summary.json')
    prepared = read(OUTPUT / 'inputs.json')
    protocol = read(OUTPUT / 'protocol.json')
    assert F(protocol['family_MC_error_exact']) == F(1, 100)
    assert F(protocol['per_model_MC_error_exact']) == F(1, 900)
    assert prepared['status'] == 'all_nine_fixed_witnesses_verified'
    checked = []
    total_count_keys = ['statistic_distribution_draws', 'chi_square_draws', 'standard_normal_scalar_draws',
                       'validation_risk_calculations', 'new_simulation_evaluations', 'raw_response_records_read',
                       'statistical_fits', 'new_algorithm_selections', 'new_validated_recommendations']
    totals = dict.fromkeys(total_count_keys, 0)
    for index, item in enumerate(inputs()):
        model = item['model_id']
        source = prepared['models'][index]
        record = read(OUTPUT / (model + '.json'))
        assert record == summary['models'][index]
        assert source['model_id'] == record['model_id'] == model
        assert source['model_index'] == record['model_index'] == index
        assert source['keys'] == record['keys'] == item['keys']
        assert list(map(F, source['beta_true_exact'])) == item['beta']
        assert F(source['variance_true_exact']) == 1
        np.testing.assert_array_equal([[float(F(v)) for v in row] for row in source['features_exact']], item['features'])
        np.testing.assert_array_equal([float(F(v)) for v in source['means_exact']], item['means'])
        np.testing.assert_array_equal([[float(F(v)) for v in row] for row in source['validation_inverse_exact']], item['covariance'])
        np.testing.assert_array_equal([float(F(v)) for v in source['validation_margin_upper_exact']], item['validation_factors'])
        assert F(source['true_optimum_exact']) == item['optimum']
        assert source['witness_hypervolume_exact'] == item['facts']['full_hypervolume_exact']
        assert source['witness_quality_ratio_exact'] == item['facts']['relative_hypervolume_exact']
        entropy = [20260923, 32, index, 0]
        assert source['seed_entropy'] == record['seed_entropy'] == entropy
        assert record['draws'] == record['sample_size'] == 65536
        generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy)))
        q = generator.chisquare(2337, 65536)
        z = generator.standard_normal((65536, 6))
        errors = (np.linalg.cholesky(item['covariance']) @ z.T).T
        risk = errors @ item['features'].T + item['means']
        risk += np.sqrt(q / 2337)[:, None] * item['validation_factors']
        accepted = risk <= 0
        masks = accepted[:, 0].astype(int) + 2 * accepted[:, 1].astype(int) + 4 * accepted[:, 2].astype(int)
        counts = np.bincount(masks, minlength=8)
        assert record['acceptance_pattern_counts'] == counts.tolist()
        assert record['quality_patterns'] == item['good_masks']
        assert list(map(F, record['pattern_hv_exact'])) == [F(int(v), item['area_denominator']) for v in item['areas']]
        assert F(record['quality_threshold_exact']) == F(9, 10) * item['optimum']
        quality = sum(int(counts[mask]) for mask in item['good_masks'])
        assert record['quality_count'] == quality
        assert record['all_retained_count'] == int(counts[7]) <= quality
        assert record['quality_without_full_retention_count'] == quality - int(counts[7])
        assert record['empty_count'] == int(counts[0])
        assert record['retained_size_counts'] == [sum(int(counts[mask]) for mask in range(8) if mask.bit_count() == k) for k in range(4)]
        expected_mean = F(sum(int(a) * int(c) for a, c in zip(item['areas'], counts)), 65536 * item['area_denominator'])
        assert F(record['mean_HV_exact']) == expected_mean
        assert F(record['mean_relative_HV_exact']) == expected_mean / item['optimum']
        assert F(record['quality_probability_exact']) == F(quality, 65536)
        assert record['quality_probability'] == quality / 65536
        assert F(record['all_retained_probability_exact']) == F(int(counts[7]), 65536)
        interval = independent_cp(quality, 65536, float(F(1, 900)))
        np.testing.assert_allclose(record['quality_MC_interval'], interval, rtol=0, atol=1e-12)
        expected_counts = {'statistic_distribution_draws': 65536, 'chi_square_draws': 65536,
                           'standard_normal_scalar_draws': 6 * 65536, 'validation_risk_calculations': 3 * 65536,
                           'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
                           'new_algorithm_selections': 0, 'new_validated_recommendations': 0}
        for key, value in expected_counts.items():
            assert record['counts'][key] == value
            totals[key] += value
        result = dict(item['facts'], status='passed', quality_count=quality,
                      quality_probability=quality / 65536, independently_inverted_CP_interval=interval)
        checked.append(result)
        print(json.dumps({'model_id': model, 'status': 'passed', 'quality_count': quality}, ensure_ascii=False), flush=True)
    for key, value in totals.items():
        assert summary['counts'][key] == value
    result = {'status': 'passed', 'models': checked,
        'independently_recreated_statistic_distribution_draws': 589824,
        'independently_recreated_validation_risks': 1769472,
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
        'new_algorithm_selections': 0, 'new_validated_recommendations': 0,
        'method': 'Independent source-input checks, shared PCG64 Q/Z replay, exact integer rectangle-strip subset HV, and Clopper-Pearson endpoints from binomial tail inversion.',
        'scope': 'Fixed truth-based witness power under known parameters and the original validation rule; numerical verification, not algorithm confirmation.'}
    with (OUTPUT / 'independent_check.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    if sys.argv[1:] == ['inputs']:
        for row in inputs():
            print(json.dumps(row['facts'], ensure_ascii=False))
    else:
        replay()
