"""S-only joint safe-quality selection, independent MC assessment, then capacity."""
import argparse
from fractions import Fraction as F
from functools import lru_cache
import time

import numpy as np

from .joint_safe_quality_selection import prepare_objectives, draw_joint, score_portfolios
from .run_fixed_portfolio_validation_power import public_context
from .run_predictive_validation_diagnostic import ROOT, MODELS, read, save, sample_summary
from .run_quality_constrained_selection import portfolio_capacity

OUTPUT = ROOT / 'outputs/joint_safe_quality_selection'
SOURCE = ROOT / 'outputs/split_validation_development/models'
PREVIOUS = ROOT / 'outputs/quality_constrained_selection/models'
SELECTION_DRAWS, ASSESSMENT_DRAWS = 1024, 4096


def candidate_family(trace):
    return sorted({tuple(sorted(row['optimizer_keys'])) for row in trace})


def choose_candidate(portfolios, success):
    totals = np.asarray(success, dtype=np.int64).sum(axis=0)
    return min(range(len(portfolios)), key=lambda i: (-int(totals[i]), tuple(portfolios[i])))


@lru_cache(maxsize=3)
def context(scale):
    public, geometry, factors = public_context(scale)
    vector = lambda values: np.array([float(F(v)) for v in values])
    matrix = lambda values: np.array([[float(F(v)) for v in row] for row in values])
    objectives = tuple(tuple(map(F, xy)) for xy in public['objectives'])
    return {'objectives': objectives, 'prepared': prepare_objectives(objectives),
        'features': matrix(public['features']), 'offsets': vector(public['offsets']),
        'scales': vector(public['scales']),
        'margins': vector([row['validation_factor_interval'][1] for row in factors]),
        'c_s': matrix(geometry['selection_inverse_exact']),
        'c_v': matrix(geometry['validation_inverse_exact'])}


def prepare():
    rows = []
    for index, model in enumerate(MODELS):
        source = read(SOURCE / model / 'rep00/selection.json')
        old = read(PREVIOUS / model / 'selection.json')
        if ((source['model_id'], source['model_index'], source['replication'], source['degrees'])
                != (model, index, 0, 776) or old['model_id'] != model):
            raise ValueError('The saved S snapshot or candidate identity differs')
        midpoint = lambda pair: str((F(pair[0]) + F(pair[1])) / 2)
        family = candidate_family(old['search_trace'])
        if tuple(old['selected_keys']) not in family:
            raise ValueError('The original quality-constrained selection is absent from its search')
        rows.append({'model_id': model, 'model_index': index, 'replication': 0,
            'beta_S_exact': list(map(midpoint, source['statistics']['coefficient_estimate_intervals'])),
            'SSE_S_exact': midpoint(source['statistics']['sse_interval']),
            'candidate_portfolios': [list(p) for p in family],
            'old_selected_keys': old['selected_keys']})
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT / 'protocol.json', {'model_ids': list(MODELS), 'replication': 0,
        'selection_draws_per_model': SELECTION_DRAWS, 'assessment_draws_per_model': ASSESSMENT_DRAWS,
        'design_count': 3125, 'capacity': 3, 'selection_degrees': 776, 'validation_degrees': 2337,
        'quality_ratio_exact': '9/10', 'seed_rule': '[20260923,35,model_index,stage]',
        'stage_definition': '0 selection; 1 independent working-probability assessment',
        'draw_order': 'Q_S, Q_V, Z_S row-major [M,6], Z_V row-major [M,6]',
        'working_reference': 'Untruncated p(beta,sigma^2) proportional to 1/sigma^2; not a posterior restricted to the public parameter bounds',
        'event': 'H_theta>0, retained set nonempty, every retained design physically feasible, and 10*HV(retained)>=9*H_theta',
        'reference_zero': 'All portfolios receive zero; frequency reported',
        'tie_rule': 'Largest success count, then smallest sorted design-key tuple',
        'candidate_source': 'Every distinct portfolio in the saved S-only search_trace; no truth filtering',
        'numeric_scope': 'Binary64 working parameter/statistic draws and risk signs; exact integer HV and quality comparisons conditional on signs',
        'sequence': 'All nine selections saved before independent MC assessment and before truth-capacity evaluation',
        'scope': 'Development selection proxy; no actual V data, new fits, simulation evaluations or validated recommendations'})
    save(OUTPUT / 'inputs.json', {'status': 'all_nine_candidate_families_saved', 'models': rows,
        'counts': {'saved_S_snapshots_read': 9, 'saved_search_records_read': 9,
            'candidate_portfolios': sum(len(row['candidate_portfolios']) for row in rows)}})


def sample_records(scored, portfolios):
    result = []
    for j, keys in enumerate(portfolios):
        successes = scored['joint_success'][:, j]
        result.append({'keys': list(keys), 'success_count': int(successes.sum()),
            'working_probability': sample_summary(successes, 1),
            'unsafe_retention_count': int(scored['unsafe_retention'][:, j].sum()),
            'empty_count': int(scored['empty'][:, j].sum())})
    return result


def compute(row, portfolios, stage):
    start = time.perf_counter()
    size = SELECTION_DRAWS if stage == 0 else ASSESSMENT_DRAWS
    seed = [20260923, 35, row['model_index'], stage]
    public = context(row['model_id'].split('_')[1])
    draws = draw_joint(np.array([float(F(b)) for b in row['beta_S_exact']]),
        float(F(row['SSE_S_exact'])), public['c_s'], public['c_v'], size, seed)
    scored = score_portfolios(public['prepared'], public['features'], public['offsets'],
        public['scales'], public['margins'], draws, portfolios)
    counts = dict(scored['counts'], joint_parameter_future_draws=size,
        chi_square_draws=2*size, standard_normal_scalar_draws=12*size,
        portfolio_event_evaluations=size*len(portfolios), new_preselections=int(stage == 0),
        new_simulation_evaluations=0, raw_response_records_read=0, V_statistics_read=0,
        new_statistical_fits=0, new_P_calibrations=0, new_validated_recommendations=0,
        seconds=time.perf_counter()-start)
    record = {'model_id': row['model_id'], 'model_index': row['model_index'], 'replication': 0,
        'status': 'completed', 'draws': size, 'seed_entropy': seed,
        'union_keys': list(map(int, scored['union_keys'])),
        'reference_HV_numerators': list(map(int, scored['reference_hv_numerators'])),
        'area_denominator': int(scored['area_denominator']),
        'reference_zero_count': int(scored['reference_zero_count']),
        'portfolio_scores': sample_records(scored, portfolios), 'counts': counts}
    return record, scored['joint_success']


def stage_summary(rows):
    compact = [{k: v for k, v in row.items() if k != 'reference_HV_numerators'} for row in rows]
    return {'status': 'completed', 'completed_models': len(rows), 'models': compact,
        'counts': {key: sum(row['counts'][key] for row in rows) for key in rows[0]['counts']}}


def select():
    inputs = read(OUTPUT / 'inputs.json')
    rows = []
    for row in inputs['models']:
        directory = OUTPUT / 'models' / row['model_id']
        directory.mkdir(parents=True, exist_ok=False)
        portfolios = row['candidate_portfolios']
        record, success = compute(row, portfolios, stage=0)
        chosen = choose_candidate(portfolios, success)
        record.update(selected_candidate_index=chosen, selected_keys=portfolios[chosen],
            old_selected_keys=row['old_selected_keys'])
        save(directory / 'selection.json', record)
        rows.append(record)
        print(row['model_id'], 'P', record['selected_keys'], 'working_successes',
              record['portfolio_scores'][chosen]['success_count'], '/', SELECTION_DRAWS, flush=True)
    save(OUTPUT / 'selection_summary.json', stage_summary(rows))


def completed_selections():
    selections = read(OUTPUT / 'selection_summary.json')
    if (selections['status'] != 'completed' or selections['completed_models'] != 9
            or [row['model_id'] for row in selections['models']] != list(MODELS)):
        raise ValueError('All nine saved S-only selections are required')
    return selections


def assess():
    selections = completed_selections()
    inputs = read(OUTPUT / 'inputs.json')
    rows = []
    for row, selection in zip(inputs['models'], selections['models']):
        portfolios = [selection['selected_keys'], row['old_selected_keys']]
        record, success = compute(row, portfolios, stage=1)
        new, old = success[:, 0].astype(np.int64), success[:, 1].astype(np.int64)
        record.update(selected_keys=portfolios[0], old_selected_keys=portfolios[1],
            paired_probability_difference=sample_summary(new-old, 1),
            paired_event_counts={'both_success': int(np.count_nonzero(new & old)),
                'new_only': int(np.count_nonzero(new & (1-old))),
                'old_only': int(np.count_nonzero((1-new) & old)),
                'neither_success': int(np.count_nonzero((1-new) & (1-old)))})
        save(OUTPUT / 'models' / row['model_id'] / 'assessment.json', record)
        rows.append(record)
        print(row['model_id'], 'new/old', [r['success_count'] for r in record['portfolio_scores']],
              'difference', record['paired_probability_difference']['mean'], flush=True)
    save(OUTPUT / 'assessment_summary.json', stage_summary(rows))


def capacity():
    selections = completed_selections()
    assessment = read(OUTPUT / 'assessment_summary.json')
    if assessment['status'] != 'completed' or assessment['completed_models'] != 9:
        raise ValueError('The fixed independent working-probability assessment must finish first')
    truths = {r['model_id']: r for r in read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    rows = []
    for selected in selections['models']:
        model = selected['model_id']
        truth = truths[model]
        if truth['uncertain_keys'] or truth['optimum_lower_exact'] != truth['optimum_upper_exact']:
            raise ValueError('True feasibility or the optimal reference is unresolved')
        objectives = context(model.split('_')[1])['objectives']
        row = {'model_id': model, 'model_index': selected['model_index'],
            'new': portfolio_capacity(objectives, selected['selected_keys'], truth),
            'old': portfolio_capacity(objectives, selected['old_selected_keys'], truth)}
        save(OUTPUT / 'models' / model / 'capacity_evaluation.json', row)
        rows.append(row)
        print(model, 'quality_capacity', float(F(row['new']['quality_capacity_ratio_exact'])),
              'all_safe', row['new']['all_safe'], flush=True)
    totals = {name: {'quality_capacity_90': sum(r[name]['has_90_percent_quality_capacity'] for r in rows),
        'already_safe_quality_90': sum(r[name]['already_safe_90_percent_quality'] for r in rows),
        'unsafe_preselections': sum(not r[name]['all_safe'] for r in rows)} for name in ('new', 'old')}
    counts = {key: selections['counts'][key]+assessment['counts'][key] for key in selections['counts']}
    save(OUTPUT / 'summary.json', {'status': 'completed', 'models': rows, 'totals': totals,
        'formal_counts': counts, 'selection_draws': selections['counts']['joint_parameter_future_draws'],
        'assessment_draws': assessment['counts']['joint_parameter_future_draws'],
        'capacity_evaluation_counts': {'portfolios_evaluated': 18, 'truth_references_read': 9},
        'scope': 'Working-probability assessment and true feasible-subset capacity on nine development S snapshots; no actual validation or algorithm confirmation'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'select', 'assess', 'capacity'))
    {'prepare': prepare, 'select': select, 'assess': assess, 'capacity': capacity}[parser.parse_args().action]()
