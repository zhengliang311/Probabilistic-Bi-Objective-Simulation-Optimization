"""Nine S-only quality-constrained selections, then oracle capacity diagnosis."""
import argparse
from fractions import Fraction as F
from functools import lru_cache
import time

import numpy as np

from .budget_hypervolume import optimal_hypervolume
from .certified_numeric import Interval as I
from .continuous_quality_bounds import _hv
from .medium_budget_problem import Z_HIGH
from .predictive_validation_selection import draw_validation_predictive, acceptance
from .quality_constrained_selection import select_by_minimum_pass_count
from .run_fixed_portfolio_validation_power import public_context
from .run_predictive_validation_diagnostic import ROOT, MODELS, read, save

OUTPUT = ROOT / 'outputs/quality_constrained_selection'
SOURCE = ROOT / 'outputs/split_validation_development/models'
DRAWS = 2048


@lru_cache(maxsize=3)
def context(scale):
    public, geometry, factors = public_context(scale)
    return {
        'features': tuple(tuple(map(F, phi)) for phi in public['features']),
        'offsets': tuple(map(F, public['offsets'])), 'scales': tuple(map(F, public['scales'])),
        'objectives': tuple(tuple(map(F, xy)) for xy in public['objectives']),
        'margins': np.array([float(F(row['validation_factor_interval'][1])) for row in factors]),
        'cov_sum': np.array([[float(F(s) + F(v)) for s, v in zip(s_row, v_row)] for s_row, v_row in
                            zip(geometry['selection_inverse_exact'], geometry['validation_inverse_exact'])])}


def estimated_reference(public, statistics):
    midpoint = lambda pair: (F(pair[0]) + F(pair[1])) / 2
    beta = tuple(map(midpoint, statistics['coefficient_estimate_intervals']))
    sse = midpoint(statistics['sse_interval'])
    if len(beta) != 6 or sse <= 0:
        raise ValueError('Require a positive saved S residual sum of squares and six coefficients')
    sigma = (I.point(sse) / 776).sqrt()
    eligible, ambiguous = [], []
    for key, (phi, offset, scale) in enumerate(zip(public['features'], public['offsets'], public['scales'])):
        mean = offset + sum((b * x for b, x in zip(beta, phi)), F(0))
        risk = I.point(mean) + Z_HIGH * scale * sigma
        if risk.hi <= 0:
            eligible.append(key)
        elif risk.lo <= 0:
            ambiguous.append(key)
    value, keys = optimal_hypervolume(public['objectives'], eligible, capacity=3)
    return {'beta_midpoint_exact': list(map(str, beta)), 'sse_midpoint_exact': str(sse),
        'sigma_interval': [str(sigma.lo), str(sigma.hi)], 'h_s_exact': str(value),
        'estimated_optimal_keys': list(keys), 'estimated_feasible_count': len(eligible),
        'numerically_ambiguous_keys_excluded': ambiguous,
        'point_estimated_risk_calculations': len(public['features'])}


def prepare():
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT / 'protocol.json', {'model_ids': list(MODELS), 'replication': 0,
        'design_count': 3125, 'capacity': 3, 'selection_draws': DRAWS,
        'selection_degrees': 776, 'validation_degrees': 2337,
        'selection_quality_fraction_exact': '9/10', 'true_evaluation_quality_fraction_exact': '9/10',
        'seed_rule': '[20260923,34,model_index,0]', 'draw_order': 'Q_S, Q_V, then six-dimensional Gaussian Z',
        'reference': 'Exact midpoints of saved S coefficient and SSE intervals; physical z_high*s risk, not m_V',
        'objective': 'Maximize minimum predicted pass count subject to HV>=0.9 H_S, then maximize HV using existing frontier tie rule',
        'candidate_set': 'All 3125 designs', 'zero_h_s': 'Empty selection, no predictive draws',
        'sequence': 'All nine selections are persisted before truth or old evaluation outcomes are read',
        'scope': 'S-only selection proxy followed by a same-data oracle capacity diagnosis; no actual validation or algorithm confirmation'})


def select_one(index):
    model = MODELS[index]
    directory = OUTPUT / 'models' / model
    directory.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    source_path = SOURCE / model / 'rep00/selection.json'
    source = read(source_path)
    if (source['model_id'], source['model_index'], source['replication'], source['degrees']) != (model, index, 0, 776):
        raise ValueError('The S snapshot identity differs')
    public = context(model.split('_')[1])
    reference = estimated_reference(public, source['statistics'])
    h_s = F(reference['h_s_exact'])
    seed = [20260923, 34, index, 0]
    counts = {'saved_S_snapshots_read': 1, 'point_estimated_risk_calculations': 3125,
        'reference_HV_optimizations': 1, 'working_predictive_draws': 0,
        'predictive_risk_calculations': 0, 'new_preselections': 1,
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'new_statistical_fits': 0,
        'V_statistics_read': 0, 'new_P_calibrations': 0, 'new_validated_recommendations': 0}
    pass_counts = np.zeros(3125, dtype=np.int64)
    if h_s > 0:
        beta_v, sigmahat_v = draw_validation_predictive(
            np.array([float(F(v)) for v in reference['beta_midpoint_exact']]),
            float(F(reference['sse_midpoint_exact'])), public['cov_sum'], DRAWS, seed)
        accepted = acceptance(np.array(public['features'], dtype=float),
            np.array(public['offsets'], dtype=float), public['margins'], beta_v, sigmahat_v)
        pass_counts = accepted.sum(axis=0)
        counts.update(working_predictive_draws=DRAWS, predictive_risk_calculations=int(accepted.size))
    result = select_by_minimum_pass_count(public['objectives'], list(map(int, pass_counts)), DRAWS, h_s)
    counts['selection_HV_optimizations'] = result['exact_hv_optimizations']
    counts['seconds'] = time.perf_counter() - start
    record = dict(result, model_id=model, model_index=index, replication=0, status='completed',
        seed_entropy=seed, reference=reference, selected_pass_counts=[int(pass_counts[k]) for k in result['selected_keys']],
        source_S_path=source_path.relative_to(ROOT).as_posix(), counts=counts)
    save(directory / 'selection.json', record)
    return record


def select_all():
    protocol = read(OUTPUT / 'protocol.json')
    if protocol['model_ids'] != list(MODELS) or protocol['selection_draws'] != DRAWS:
        raise ValueError('The fixed model panel or draw count differs')
    rows = []
    for index, model in enumerate(MODELS):
        row = select_one(index)
        rows.append(row)
        print(model, 'H_S', row['h_s_exact'], 'k', row['k'], 'P', row['selected_keys'], flush=True)
    counts = {key: sum(row['counts'][key] for row in rows) for key in rows[0]['counts']}
    save(OUTPUT / 'selection_summary.json', {'status': 'completed', 'completed_models': len(rows),
        'models': rows, 'counts': counts})


def portfolio_capacity(objectives, keys, truth):
    feasible = set(truth['feasible_keys'])
    optimum = F(truth['optimum_lower_exact'])
    feasible_keys = [key for key in keys if key in feasible]
    value = _hv(objectives, feasible_keys)
    full_value = _hv(objectives, keys)
    return {'keys': keys, 'feasible_keys': feasible_keys, 'all_safe': set(keys) <= feasible,
        'empty': not keys, 'hypervolume_exact': str(full_value),
        'feasible_hypervolume_exact': str(value), 'true_optimum_exact': str(optimum),
        'quality_capacity_ratio_exact': str(value / optimum),
        'has_90_percent_quality_capacity': bool(keys) and value >= F(9, 10) * optimum,
        'already_safe_90_percent_quality': bool(keys) and set(keys) <= feasible and value >= F(9, 10) * optimum}


def evaluate():
    selections = read(OUTPUT / 'selection_summary.json')
    if (selections['status'] != 'completed' or selections['completed_models'] != 9
            or [row['model_id'] for row in selections['models']] != list(MODELS)):
        raise ValueError('Require all nine persisted selections before truth evaluation')
    truths = {row['model_id']: row for row in read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    rows = []
    for selected in selections['models']:
        model = selected['model_id']
        truth = truths[model]
        if truth['uncertain_keys'] or truth['optimum_lower_exact'] != truth['optimum_upper_exact']:
            raise ValueError('The true feasible or optimal reference is unresolved')
        old_split = read(SOURCE / model / 'rep00/selection.json')['selected_keys']
        old_ehv = read(ROOT / 'outputs/predictive_validation_development/models' / model / 'rep00/selection.json')['selected_keys']
        objectives = context(model.split('_')[1])['objectives']
        outcomes = {name: portfolio_capacity(objectives, keys, truth) for name, keys in
                    (('quality_constrained', selected['selected_keys']), ('old_split', old_split), ('old_predictive_HV', old_ehv))}
        row = {'model_id': model, 'model_index': selected['model_index'], 'replication': 0, **outcomes,
            'h_s_to_true_optimum_ratio_exact': str(F(selected['h_s_exact']) / F(truth['optimum_lower_exact'])),
            'tau_to_true_optimum_ratio_exact': str(F(selected['tau_exact']) / F(truth['optimum_lower_exact']))}
        save(OUTPUT / 'models' / model / 'capacity_evaluation.json', row)
        rows.append(row)
        print(model, {name: round(float(F(outcomes[name]['quality_capacity_ratio_exact'])), 5) for name in outcomes}, flush=True)
    totals = {name: {'quality_capacity_90': sum(row[name]['has_90_percent_quality_capacity'] for row in rows),
        'already_safe_quality_90': sum(row[name]['already_safe_90_percent_quality'] for row in rows),
        'unsafe_preselections': sum(not row[name]['all_safe'] for row in rows)}
        for name in ('quality_constrained', 'old_split', 'old_predictive_HV')}
    save(OUTPUT / 'summary.json', {'status': 'completed', 'models': rows, 'totals': totals,
        'selection_counts': selections['counts'],
        'evaluation_counts': {'portfolios_evaluated': 27, 'truth_references_read': 9,
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'V_statistics_read': 0,
            'new_statistical_fits': 0, 'new_P_calibrations': 0, 'new_validated_recommendations': 0},
        'scope': 'Nine reused S snapshots; feasible-subset HV is only an upper capacity for safe deletion, not actual validation performance'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'select', 'evaluate'))
    {'prepare': prepare, 'select': select_all, 'evaluate': evaluate}[parser.parse_args().action]()
