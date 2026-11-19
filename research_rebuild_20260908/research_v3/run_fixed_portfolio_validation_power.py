"""Prespecified power of nine existing oracle portfolios under fixed validation."""
from fractions import Fraction as F
from functools import lru_cache
import argparse
import time

import numpy as np

from .certified_numeric import Interval as I
from .continuous_quality_bounds import _hv
from .directional_confirmation_summary import binomial_interval
from .fixed_portfolio_validation_power import draw_validation_statistics, outcome_counts
from .medium_budget_problem import Z_HIGH
from .predictive_validation_selection import acceptance
from .run_predictive_validation_diagnostic import ROOT, MODELS, read, save

PANEL = ROOT / 'outputs/model_structure_panel'
GEOMETRY = ROOT / 'outputs/split_validation_geometry'
OUTPUT = ROOT / 'outputs/fixed_portfolio_validation_power'
DRAWS = 65536
RHO = F(9, 10)
MARGIN = F(1, 25)
FAMILY_ERROR = F(1, 100)


@lru_cache(maxsize=3)
def public_context(scale):
    public = read(PANEL / 'public' / (scale + '.json.gz'))
    geometry = read(GEOMETRY / (scale + '_geometry.json.gz'))
    factors = read(GEOMETRY / (scale + '_factors.json.gz'))['rows']
    if (geometry['validation_degrees'] != 2337 or len(geometry['validation_keys']) != 2343
            or [row['key'] for row in factors] != list(range(3125))):
        raise ValueError('The fixed validation design or factor alignment differs')
    return public, geometry, factors


def prepare():
    definitions = read(PANEL / 'model_definitions.json')
    diagnosis = read(PANEL / 'quality_margin_diagnosis.json')
    truths = read(PANEL / 'evaluation_inputs/truths.json')['worlds']
    if tuple(model['id'] for model in definitions['models']) != MODELS:
        raise ValueError('The nine fixed model identities changed')
    variance = F(definitions['true_variance_multiplier_exact'])
    sigma = I.point(variance).sqrt()
    inputs = []
    for index, model in enumerate(definitions['models']):
        model_id, scale = model['id'], model['scale_id']
        public, geometry, factors = public_context(scale)
        truth = next(t for t in truths if t['model_id'] == model_id)
        curve = next(m for m in diagnosis['models'] if m['model_id'] == model_id)
        item = next(row for row in curve['physical_risk_margin_curve'] if F(row['physical_risk_margin_exact']) == MARGIN)
        keys = item['lower_optimizer_keys']
        if (not 1 <= len(keys) <= 3 or len(set(keys)) != len(keys)
                or not set(keys) <= set(truth['feasible_keys']) or truth['uncertain_keys']
                or truth['optimum_lower_exact'] != truth['optimum_upper_exact']
                or F(truth['true_variance_multiplier_exact']) != variance):
            raise ValueError('The prescribed witness or true feasible reference is unresolved')
        beta = tuple(map(F, next(g['coefficients_exact'] for g in definitions['gradients'] if g['id'] == model['gradient_id'])))
        features = [tuple(map(F, public['features'][k])) for k in keys]
        offsets = [F(public['offsets'][k]) for k in keys]
        means = [offset + sum((b * x for b, x in zip(beta, phi)), F(0)) for phi, offset in zip(features, offsets)]
        risk_upper = [F((I.point(mu) + Z_HIGH * F(public['scales'][k]) * sigma).hi) for k, mu in zip(keys, means)]
        objectives = tuple(tuple(map(F, xy)) for xy in public['objectives'])
        hv = _hv(objectives, keys)
        optimum = F(truth['optimum_lower_exact'])
        if (any(r > -MARGIN for r in risk_upper) or hv < RHO * optimum
                or hv != F(item['optimum_hypervolume']['lower_exact'])
                or item['optimum_hypervolume']['lower_exact'] != item['optimum_hypervolume']['upper_exact']):
            raise ValueError('The saved witness does not establish the prescribed margin and quality')
        inputs.append({'model_id': model_id, 'model_index': index, 'keys': keys,
            'beta_true_exact': list(map(str, beta)), 'variance_true_exact': str(variance),
            'features_exact': [list(map(str, phi)) for phi in features],
            'offsets_exact': list(map(str, offsets)), 'means_exact': list(map(str, means)),
            'objectives_exact': [list(map(str, objectives[k])) for k in keys],
            'validation_inverse_exact': geometry['validation_inverse_exact'],
            'validation_margin_upper_exact': [str(F(factors[k]['validation_factor_interval'][1])) for k in keys],
            'true_risk_upper_exact': list(map(str, risk_upper)),
            'witness_hypervolume_exact': str(hv), 'true_optimum_exact': str(optimum),
            'witness_quality_ratio_exact': str(hv / optimum),
            'seed_entropy': [20260923, 32, index, 0]})
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT / 'protocol.json', {'model_ids': list(MODELS), 'draws_per_model': DRAWS,
        'variance_degrees': 2337, 'validation_observations': 2343, 'budget_per_method': 3125,
        'capacity': 3, 'physical_margin_exact': str(MARGIN), 'quality_ratio_exact': str(RHO),
        'family_MC_error_exact': str(FAMILY_ERROR), 'per_model_MC_error_exact': str(FAMILY_ERROR / 9),
        'random_stream': 'Generator(PCG64(SeedSequence([20260923,32,model_index,0])))',
        'draw_order': 'Q chi-square(2337), then row-major standard Gaussian Z with shape (65536,6)',
        'distribution': 'beta_V=beta_true+sqrt(variance_true)*Z@chol(C_V).T; sigmahat_V=sqrt(variance_true*Q/2337)',
        'intervals': 'Two-sided Clopper-Pearson numerical intervals for nine quality probabilities, total MC error 0.01',
        'source_portfolios': 'outputs/model_structure_panel/quality_margin_diagnosis.json, m=1/25 lower_optimizer_keys',
        'numeric_scope': 'Binary64 statistic draws and acceptance; exact hypervolume and quality comparison conditional on acceptance masks',
        'scope': 'Known-parameter power of fixed oracle portfolios, not a deployable selection rule or independent algorithm confirmation.'})
    save(OUTPUT / 'inputs.json', {'status': 'all_nine_fixed_witnesses_verified', 'models': inputs,
        'physical_risks_checked': sum(len(row['keys']) for row in inputs),
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0})


def run_model(row):
    started = time.perf_counter()
    vector = lambda values: np.array([float(F(x)) for x in values])
    matrix = lambda values: np.array([[float(F(x)) for x in line] for line in values])
    beta_v, sigmahat_v = draw_validation_statistics(vector(row['beta_true_exact']),
        float(F(row['variance_true_exact'])), matrix(row['validation_inverse_exact']), DRAWS, row['seed_entropy'])
    accepted = acceptance(matrix(row['features_exact']), vector(row['offsets_exact']),
                          vector(row['validation_margin_upper_exact']), beta_v, sigmahat_v)
    result = outcome_counts(row['objectives_exact'], accepted, F(row['true_optimum_exact']), RHO)
    quality, all_retained = result['quality_count'], result['all_retained_count']
    return {'model_id': row['model_id'], 'model_index': row['model_index'], 'status': 'completed',
        'keys': row['keys'], 'draws': DRAWS, 'seed_entropy': row['seed_entropy'],
        'witness_quality_ratio_exact': row['witness_quality_ratio_exact'], **result,
        'quality_probability_exact': str(F(quality, DRAWS)), 'quality_probability': quality / DRAWS,
        'quality_MC_interval': binomial_interval(quality, DRAWS, error=float(FAMILY_ERROR / 9)),
        'all_retained_probability_exact': str(F(all_retained, DRAWS)),
        'all_retained_probability': all_retained / DRAWS,
        'quality_without_full_retention_count': quality - all_retained,
        'counts': {'statistic_distribution_draws': DRAWS, 'chi_square_draws': DRAWS,
            'standard_normal_scalar_draws': 6 * DRAWS, 'validation_risk_calculations': int(accepted.size),
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
            'new_algorithm_selections': 0, 'new_validated_recommendations': 0,
            'seconds': time.perf_counter() - started}}


def run():
    protocol = read(OUTPUT / 'protocol.json')
    inputs = read(OUTPUT / 'inputs.json')
    if (protocol['model_ids'] != list(MODELS) or protocol['draws_per_model'] != DRAWS
            or inputs['status'] != 'all_nine_fixed_witnesses_verified'
            or [row['model_id'] for row in inputs['models']] != list(MODELS)):
        raise ValueError('Require all nine fixed inputs and the prescribed draw count')
    rows = []
    for row in inputs['models']:
        result = run_model(row)
        save(OUTPUT / (row['model_id'] + '.json'), result)
        rows.append(result)
        print(result['model_id'], result['quality_count'], result['quality_MC_interval'],
              'full', result['all_retained_count'], flush=True)
    counts = {key: sum(row['counts'][key] for row in rows) for key in rows[0]['counts']}
    save(OUTPUT / 'summary.json', {'status': 'completed', 'models': rows, 'counts': counts,
        'scope': protocol['scope'], 'MC_intervals_scope': protocol['intervals'],
        'numeric_scope': protocol['numeric_scope']})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'run'))
    {'prepare': prepare, 'run': run}[parser.parse_args().action]()
