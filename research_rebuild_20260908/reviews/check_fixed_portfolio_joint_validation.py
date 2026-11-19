"""Independent rank/power recount, plus high-precision pivot spot checks."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from math import ceil, lcm, sqrt
import json
import sys
import numpy as np

from check_predictive_validation_diagnostic import ROOT, read, strip_area

sys.path.insert(0, str(ROOT))
from research_v3.directional_pivot_numeric import prepare_geometry, pivot_bounds

OUTPUT = ROOT / 'outputs/fixed_portfolio_joint_validation'
M, N, RANK = 131072, 65536, 125305
Z_PLUS = F('1.281551565545')


def dec(value):
    value = F(value)
    return D(value.numerator) / D(value.denominator)


def direct_setup(covariance, features, h, scales):
    with localcontext() as ctx:
        ctx.prec = 120
        lower = [[D(0) for _ in range(6)] for _ in range(6)]
        for i in range(6):
            for j in range(i + 1):
                residual = dec(covariance[i][j]) - sum((lower[i][k] * lower[j][k] for k in range(j)), D(0))
                lower[i][j] = residual.sqrt() if i == j else residual / lower[j][j]
        directions, lambdas = [], []
        for phi, value, scale in zip(features, h, scales):
            root = dec(value).sqrt()
            directions.append([sum((lower[i][j] * dec(phi[i]) for i in range(j, 6)), D(0)) / root for j in range(6)])
            lambdas.append(dec(Z_PLUS * scale) / root)
        return directions, lambdas


def direct_pivot(z, q, directions, lambdas):
    with localcontext() as ctx:
        ctx.prec = 120
        radius = (D.from_float(float(q)) / D(2337)).sqrt()
        normals = [D.from_float(float(v)) for v in z]
        return max(((-sum((a * b for a, b in zip(direction, normals)), D(0)) + lam) / radius - lam)
                   for direction, lam in zip(directions, lambdas))


def check_calibration(public, old_input, record):
    index = public['model_index']
    assert public['keys'] == old_input['keys'] == record['keys']
    assert public['features_exact'] == old_input['features_exact']
    assert public['validation_inverse_exact'] == old_input['validation_inverse_exact']
    assert not {'beta_true_exact', 'variance_true_exact', 'means_exact', 'true_optimum_exact'} & set(public)
    phi = [list(map(F, row)) for row in public['features_exact']]
    covariance = [list(map(F, row)) for row in public['validation_inverse_exact']]
    h = [sum((p[i] * covariance[i][j] * p[j] for i in range(6) for j in range(6)), F(0)) for p in phi]
    assert h == list(map(F, public['h_validation_exact']))
    scales = list(map(F, public['scales_exact']))
    raw_public = read(ROOT / f"outputs/model_structure_panel/public/s{index % 3}.json.gz")
    assert scales == [F(raw_public['scales'][key]) for key in public['keys']]
    entropy = [20260923, 33, index, 0]
    assert public['calibration_seed_entropy'] == record['seed_entropy'] == entropy
    assert record['samples'] == M and record['order_statistic'] == RANK and record['degrees'] == 2337
    content, error = F(8550, 8999), F(1, 9000)
    assert F(record['conditional_content_exact']) == content
    assert F(record['calibration_error_exact']) == error
    assert F(record['marginal_coverage_lower_exact']) == content * (1 - error) == F(19, 20)
    with localcontext() as ctx:
        ctx.prec = 120
        epsilon = (D(9000).ln() / D(2 * M)).sqrt()
        lo_e, hi_e = map(F, record['hoeffding_error_interval_exact'])
        assert dec(lo_e) <= epsilon <= dec(hi_e)
        assert ceil(dec(M) * (dec(content) + epsilon)) == RANK
    assert F(RANK, M) - F(record['hoeffding_error_upper_exact']) >= content
    generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy)))
    q = generator.chisquare(2337, M)
    z = generator.standard_normal((M, 6))
    prepared = prepare_geometry(covariance, phi, h, scales, Z_PLUS)
    low, high = pivot_bounds(z, q, prepared, degrees=2337)
    order = np.argsort(high, kind='stable')
    critical = F(float(high[order[RANK - 1]]))
    critical_low = F(float(np.sort(low)[RANK - 1]))
    assert critical == F(record['critical_upper_exact'])
    assert critical_low == F(record['critical_lower_exact'])
    assert list(map(F, record['sample_order_statistic_interval_exact'])) == [critical_low, critical]
    for key, count in [('definite_count_at_selected_critical', np.count_nonzero(high <= float(critical))),
                       ('possible_count_at_selected_critical', np.count_nonzero(low <= float(critical))),
                       ('upper_endpoints_strictly_below_critical', np.count_nonzero(high < float(critical))),
                       ('upper_endpoints_equal_to_critical', np.count_nonzero(high == float(critical)))]:
        assert record[key] == int(count)
    samples = sorted({0, M // 2, M - 1, int(order[RANK - 1]), int(np.argmin(q)), int(np.argmax(np.max(np.abs(z), axis=1)))})
    directions, lambdas = direct_setup(covariance, phi, h, scales)
    for sample in samples:
        exact = direct_pivot(z[sample], q[sample], directions, lambdas)
        assert D.from_float(float(low[sample])) <= exact <= D.from_float(float(high[sample]))
    tightened = loosened = unchanged = 0
    for value, scale, interval, old_margin, difference in zip(h, scales, record['new_margin_intervals'],
             public['old_margin_upper_exact'], record['margin_upper_differences_exact']):
        with localcontext() as ctx:
            ctx.prec = 120
            actual = dec(Z_PLUS * scale) + dec(critical) * dec(value).sqrt()
            assert dec(interval[0]) <= actual <= dec(interval[1])
        delta = F(interval[1]) - F(old_margin)
        assert delta == F(difference)
        tightened += delta < 0
        loosened += delta > 0
        unchanged += delta == 0
    assert [record['tightened_points'], record['loosened_points'], record['unchanged_points']] == [tightened, loosened, unchanged]
    assert record['counts']['pivotal_samples'] == M
    assert record['counts']['chi_square_variates_drawn'] == M
    assert record['counts']['gaussian_coordinates_drawn'] == 6 * M
    assert record['counts']['direction_projections_computed'] == 3 * M
    for key in ['raw_response_records_read', 'new_simulation_evaluations', 'new_statistical_fits', 'new_recommendations']:
        assert record['counts'][key] == 0
    return {'critical_exact': str(critical), 'direct_120_digit_pivots_checked': len(samples),
            'tightened_points': tightened, 'loosened_points': loosened}, record['counts']


def check_power(old_input, calibrated, record):
    index = old_input['model_index']
    entropy = [20260923, 33, index, 1]
    assert record['seed_entropy'] == entropy and record['draws'] == N
    objectives = [list(map(F, row)) for row in old_input['objectives_exact']]
    unit = lcm(*(v.denominator for row in objectives for v in row))
    coordinates = [[int(v * unit) for v in row] for row in objectives]
    areas = [strip_area(coordinates, [j for j in range(3) if mask & (1 << j)], unit) for mask in range(8)]
    optimum = F(old_input['true_optimum_exact'])
    good = [mask for mask, area in enumerate(areas) if F(area, unit * unit) >= F(9, 10) * optimum]
    array = lambda rows: np.array([[float(F(v)) for v in row] for row in rows])
    means = np.array([float(F(v)) for v in old_input['means_exact']])
    variance = float(F(old_input['variance_true_exact']))
    generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy)))
    q = generator.chisquare(2337, N)
    z = generator.standard_normal((N, 6))
    errors = (np.linalg.cholesky(array(old_input['validation_inverse_exact'])) @ z.T).T * sqrt(variance)
    estimated_mean = errors @ array(old_input['features_exact']).T + means
    sigmahat = np.sqrt(variance * q / 2337)
    masks, qualities = {}, {}
    for method, margins in [('new', [pair[1] for pair in calibrated['new_margin_intervals']]),
                            ('old', old_input['validation_margin_upper_exact'])]:
        accepted = estimated_mean + sigmahat[:, None] * np.array([float(F(v)) for v in margins]) <= 0
        mask = accepted[:, 0].astype(int) + 2 * accepted[:, 1].astype(int) + 4 * accepted[:, 2].astype(int)
        counts = np.bincount(mask, minlength=8)
        saved = record[method]
        assert saved['acceptance_pattern_counts'] == counts.tolist()
        assert saved['quality_patterns'] == good
        assert list(map(F, saved['pattern_hv_exact'])) == [F(area, unit * unit) for area in areas]
        quality = np.isin(mask, good)
        assert saved['quality_count'] == int(quality.sum())
        assert saved['all_retained_count'] == int(counts[7])
        assert saved['empty_count'] == int(counts[0])
        assert saved['retained_size_counts'] == [sum(int(counts[p]) for p in range(8) if p.bit_count() == k) for k in range(4)]
        mean = F(sum(area * int(count) for area, count in zip(areas, counts)), N * unit * unit)
        assert F(saved['mean_HV_exact']) == mean and F(saved['mean_relative_HV_exact']) == mean / optimum
        assert F(record[f'{method}_quality_probability_exact']) == F(int(quality.sum()), N)
        masks[method], qualities[method] = mask, quality
    cross = np.bincount(8 * masks['new'] + masks['old'], minlength=64).reshape(8, 8)
    assert record['paired_acceptance_pattern_counts_new_by_old'] == cross.tolist()
    difference = qualities['new'].astype(int) - qualities['old'].astype(int)
    total, squares = int(difference.sum()), int(difference @ difference)
    mean, se2 = F(total, N), F(N * squares - total * total, N * N * (N - 1))
    assert F(record['paired_quality_difference']['mean_exact']) == mean
    assert F(record['paired_quality_difference']['standard_error_squared_exact']) == se2
    assert abs(record['paired_quality_difference']['standard_error'] - sqrt(float(se2))) < 1e-15
    assert record['new_only_quality_success'] == int(np.count_nonzero(difference == 1))
    assert record['old_only_quality_success'] == int(np.count_nonzero(difference == -1))
    for key in ['new_simulation_evaluations', 'raw_response_records_read', 'statistical_fits', 'new_algorithm_selections', 'new_validated_recommendations']:
        assert record['counts'][key] == 0
    assert record['counts']['power_statistic_draws'] == record['counts']['chi_square_draws'] == N
    assert record['counts']['standard_normal_scalar_draws'] == 6 * N
    assert record['counts']['new_rule_risk_calculations'] == record['counts']['old_rule_risk_calculations'] == 3 * N
    return {'new_quality_count': int(qualities['new'].sum()), 'old_quality_count': int(qualities['old'].sum()),
            'paired_difference_exact': str(mean), 'paired_SE_squared_exact': str(se2)}, record['counts']


def main():
    publics = read(OUTPUT / 'calibration_inputs.json')['models']
    old_inputs = read(ROOT / 'outputs/fixed_portfolio_validation_power/inputs.json')['models']
    summary = read(OUTPUT / 'summary.json')
    calibrations = read(OUTPUT / 'calibration_summary.json')
    results, cal_counts, power_counts = [], [], []
    for index, (public, old_input) in enumerate(zip(publics, old_inputs)):
        model = f'g{index // 3}_s{index % 3}'
        assert public['model_id'] == old_input['model_id'] == model
        directory = OUTPUT / 'models' / model
        cal, power = read(directory / 'calibration.json'), read(directory / 'power.json')
        assert cal == calibrations['models'][index] and power == summary['models'][index]
        cal_result, c_count = check_calibration(public, old_input, cal)
        power_result, p_count = check_power(old_input, cal, power)
        result = dict(model_id=model, status='passed', **cal_result, **power_result)
        results.append(result)
        cal_counts.append(c_count)
        power_counts.append(p_count)
        print(json.dumps({k: result[k] for k in ['model_id', 'status', 'new_quality_count', 'old_quality_count']}, ensure_ascii=False), flush=True)
    assert len(results) == 9
    for counts, saved in [(cal_counts, summary['calibration_counts']), (power_counts, summary['power_counts'])]:
        for key, value in saved.items():
            assert sum(row[key] for row in counts) == value
    assert summary['total_tightened_points'] == sum(row['tightened_points'] for row in results)
    assert summary['total_loosened_points'] == sum(row['loosened_points'] for row in results)
    record = {'status': 'passed', 'models': results,
        'independently_recreated_calibration_samples': 9 * M,
        'independently_recreated_power_samples': 9 * N,
        'direct_120_digit_pivots_checked': sum(row['direct_120_digit_pivots_checked'] for row in results),
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
        'new_algorithm_selections': 0, 'new_validated_recommendations': 0,
        'method': 'Existing outward kernel for same public calibration samples, independent sorting/rank and 120-digit direct pivot spot checks; independent shared power draws, rectangle-strip HV, joint masks and exact paired moments.',
        'scope': 'Numerical verification of fixed oracle-portfolio calibration and power; no algorithm confirmation.'}
    with (OUTPUT / 'independent_check.json').open('x', encoding='utf-8') as handle:
        json.dump(record, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
