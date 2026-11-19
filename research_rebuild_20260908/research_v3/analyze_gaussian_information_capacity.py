"""Fixed analytical information study; no observed responses or evaluator files.

The finite witness grid diagnoses the original continuous parameter class.
It never replaces that class or changes a recommendation.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import time

from .continuous_quality_bounds import evaluate_quality_bounds
from .gaussian_information_capacity import gaussian_kl_capacity, required_information_for_success, success_probability_upper
from .location_scale_problem import make_location_scale_problem
from .location_scale_reference import ParameterBox


ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (12, 24, 32)
TARGETS = (F(1, 2), F(4, 5), F(9, 10), F(1))
DELTA = F(1, 20)


def _save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select_witness(source_quality_lower, target, alternatives, capacities):
    """Require a strictly smaller possible optimum in the alternative world.

    Select the smallest upper KL, breaking ties by the public grid index.
    Input alternatives must retain all public candidate indices, even when
    their quality is unclassified. Unclassified quality cannot qualify.
    """
    threshold = F(source_quality_lower) * F(target)
    qualified = sorted(row['candidate_index'] for row in alternatives
                       if threshold > 0 and row['quality']['quality_upper_bound_exact'] is not None
                       and F(row['quality']['quality_upper_bound_exact']) < threshold)
    selected = min(qualified, key=lambda index: (F(capacities[index]['capacity_interval'][1]), index)) if qualified else None
    return threshold, qualified, selected


def run(output):
    output = Path(output).resolve()
    if not output.is_relative_to((ROOT / 'outputs').resolve()):
        raise ValueError('The study output must be a new directory under this research outputs directory')
    if output.exists():
        raise FileExistsError('Refusing to replace an earlier study')
    started = time.perf_counter()
    output.mkdir(parents=True)
    sources = [Path(__file__), ROOT/'research_v3/gaussian_information_capacity.py',
               ROOT/'research_v3/continuous_quality_bounds.py', ROOT/'research_v3/certified_numeric.py',
               ROOT/'research_v3/location_scale_reference.py', ROOT/'research_v3/location_scale_problem.py',
               ROOT/'reviews/information_quality_study_specification.md']
    (output/'source_snapshot').mkdir()
    source_hashes = {}
    for source in sources:
        relative = source.relative_to(ROOT).as_posix()
        destination = output/'source_snapshot'/relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())
        source_hashes[relative] = _hash(source)
    problem = make_location_scale_problem()
    domain = ParameterBox(*problem.theta_bounds, *problem.variance_multiplier_bounds)
    grid = [(i, j, F(-1, 5)+F(i, 16), F(1, 2)+F(11*j, 80)) for i in range(9) for j in range(9)]
    protocol = {
        'analysis': 'Gaussian raw-response transcript information capacity and fixed quality alternatives',
        'source_hashes': source_hashes, 'source_worlds': [[str(t), str(v)] for t, v in problem.corner_parameters],
        'budgets': list(BUDGETS), 'relative_quality_targets': list(map(str, TARGETS)), 'error_probability': str(DELTA),
        'public_domain': domain.as_dict(), 'beta': str(problem.minimum_probability), 'capacity': problem.capacity,
        'alternative_grid': [{'candidate_index': index, 'grid_index': [i,j], 'parameter': [str(t),str(v)]}
                             for index, (i,j,t,v) in enumerate(grid)],
        'common_bad_world': ['3/10', '8/5'], 'binary_kl_bisections': 56,
        'model_scope': 'known deterministic objectives and known m_x,s_x; common unknown theta and variance multiplier v; conditionally Gaussian original responses',
        'algorithm_scope': 'same parameter-independent action, stopping, recommendation and randomization kernels; at most N raw calls, each full design at most once',
        'common_event': 'recommendation is nonempty; at the all-infeasible alternative this implies an unsafe recommendation',
        'quality_event': 'same geometric HV(R) >= rho * H0_L at both parameters; with H1_U < rho * H0_L every such alternative-world recommendation is unsafe',
        'quality_implication': 'the event HV(R) >= rho * true H0 is a subset of the reported geometric event; the upper bound also bounds safe high-quality success',
        'witness_rule': 'strict exact H1_U < rho H0_L; minimize directed KL capacity upper, then candidate index',
        'scope_limit': 'finite witness search is not a continuous optimum; necessary information is not sufficient; no learning or confidence-set contraction rate',
        'observed_response_files_read': [], 'new_raw_calls': 0, 'external_evaluation_calls': 0,
        'independent_confirmation_samples': 0,
    }
    _save(output/'protocol.json', protocol)
    events = [{'event': 'protocol_saved_before_analytical_results', 'protocol_sha256': _hash(output/'protocol.json')}]
    _save(output/'execution_events.json', events)

    def point_quality(theta, variance):
        point = ParameterBox(theta,theta,variance,variance)
        return evaluate_quality_bounds(problem.means,problem.standard_deviations,problem.objectives,(point,),
                                       domain=domain, threshold=problem.threshold, beta=problem.minimum_probability,
                                       capacity=problem.capacity)

    worlds = [{'world': index, 'parameter': list(map(str, parameter)), 'quality': point_quality(*parameter)}
              for index, parameter in enumerate(problem.corner_parameters)]
    alternatives = [{'candidate_index': index, 'grid_index': [i,j], 'parameter': [str(t),str(v)], 'quality': point_quality(t,v)}
                    for index, (i,j,t,v) in enumerate(grid)]
    _save(output/'point_quality.json', {'source_worlds': worlds, 'alternatives': alternatives})
    bad_index = 80
    bad = alternatives[bad_index]
    classes = bad['quality']['corner_bounds'][0]['design_classifications']
    assert F(bad['quality']['quality_upper_bound_exact']) == 0
    assert len(classes) == 32 and all(F(row['probability_interval'][1]) < problem.minimum_probability for row in classes)
    candidates, by_pair = [], {}
    for world in worlds:
        for budget in BUDGETS:
            by_pair[world['world'], budget] = {}
            for alternative in alternatives:
                capacity = gaussian_kl_capacity(problem.standard_deviations, world['parameter'], alternative['parameter'], budget)
                by_pair[world['world'], budget][alternative['candidate_index']] = capacity
                candidates.append({'world': world['world'], 'budget': budget, 'candidate_index': alternative['candidate_index'], 'capacity': capacity})
    _save(output/'capacity_candidates.json', candidates)
    required_half = required_information_for_success(F(1,2), error_probability=DELTA)
    common, quality_rows = [], []
    for world in worlds:
        for budget in BUDGETS:
            capacities = by_pair[world['world'],budget]
            capacity = capacities[bad_index]
            inversion = success_probability_upper(F(capacity['capacity_interval'][1]), alternative_event_probability_upper=DELTA)
            gap = F(required_half['required_information_interval'][0])-F(capacity['capacity_interval'][1])
            common.append({'world': world['world'], 'budget': budget, 'source_parameter': world['parameter'],
                           'alternative_parameter': bad['parameter'], 'capacity': capacity, 'inversion': inversion,
                           'strict_half_probability_excluded': gap > 0, 'strict_half_information_gap_lower_exact': str(gap),
                           'required_half_success_information': required_half})
            for target in TARGETS:
                threshold, qualified, selected = select_witness(world['quality']['cover_optimum_lower_bound_exact'], target, alternatives, capacities)
                row = {'world': world['world'], 'budget': budget, 'rho': str(target), 'source_parameter': world['parameter'],
                       'source_optimum_lower_exact': world['quality']['cover_optimum_lower_bound_exact'],
                       'geometric_threshold_exact': str(threshold), 'qualified_candidate_indices': qualified,
                       'selected_candidate_index': selected, 'alternative_quality_upper_exact': None,
                       'alternative_parameter': None, 'capacity': None,
                       'inversion': {'success_probability_upper_exact': '1', 'nontrivial_bound': False,
                                     'reason': 'fixed panel supplies no qualified alternative'}}
                if selected is not None:
                    row.update(alternative_parameter=alternatives[selected]['parameter'],
                               alternative_quality_upper_exact=alternatives[selected]['quality']['quality_upper_bound_exact'],
                               capacity=capacities[selected],
                               inversion=success_probability_upper(F(capacities[selected]['capacity_interval'][1]), alternative_event_probability_upper=DELTA))
                quality_rows.append(row)
    assert len(common) == 12 and len(quality_rows) == 48 and len(candidates) == 972
    _save(output/'common_bad_world_bounds.json', common)
    _save(output/'quality_success_bounds.json', quality_rows)
    summary = {
        'source_worlds': 4, 'alternative_worlds': 81, 'common_bad_world_rows': len(common),
        'quality_rows': len(quality_rows), 'capacity_candidate_rows': len(candidates),
        'new_raw_calls': 0, 'external_evaluation_calls': 0, 'independent_confirmation_samples': 0,
        'bad_world_all_designs_proved_infeasible': True,
        'point_optimum_bounds_all_equal': all(row['quality']['cover_optimum_lower_bound_exact'] == row['quality']['quality_upper_bound_exact'] for row in worlds+alternatives),
        'quality_nontrivial_upper_bounds': sum(row['inversion']['nontrivial_bound'] for row in quality_rows),
        'quality_rows_without_witness': sum(row['selected_candidate_index'] is None for row in quality_rows),
        'hardest_world_all_designs_common_bound': next(row for row in common if row['world']==3 and row['budget']==32),
        'elapsed_seconds': time.perf_counter()-started,
        'limitations': ['finite fixed analytical panel', 'uniform safety over stated continuous model class required',
                        'at most N original calls and no repeated full designs', 'necessary conditions only',
                        'known deterministic objectives and known designwise mean/scale functions'],
    }
    _save(output/'summary.json', summary)
    lines = ['# Gaussian information capacity: fixed analytical diagnostic', '',
             'No new observations were generated or replayed. This study reads only the public analytical model.', '',
             'The event is the same geometric recommendation event in both worlds. All logarithms are natural.', '',
             '| Source world | N | Common-bad nonempty probability upper |', '|---|---:|---:|']
    lines += [f"| {row['world']} | {row['budget']} | {float(F(row['inversion']['success_probability_upper_exact'])):.9f} |" for row in common]
    lines += ['', 'Decimals below display exact rational upper endpoints; use JSON for rigorous comparisons.', '',
              '| World | N | Relative target | Qualified witnesses | Success probability upper |', '|---|---:|---:|---:|---:|']
    lines += [f"| {row['world']} | {row['budget']} | {row['rho']} | {len(row['qualified_candidate_indices'])} | {float(F(row['inversion']['success_probability_upper_exact'])):.9f} |" for row in quality_rows]
    lines += ['', 'The common-bad upper bound applies directly to nonempty output, without subtracting a second safety allowance.',
              'Quality bounds also limit safe high-quality success, since it is a subset of the geometric event.',
              'Passing a necessary-information test does not establish attainability. No result asserts a general sample-complexity rate or global witness optimality.', '']
    (output/'REPORT.md').write_text('\n'.join(lines), encoding='utf-8')
    events.append({'event': 'fixed_analytical_panel_saved', 'summary_sha256': _hash(output/'summary.json'),
                   'quality_rows': len(quality_rows), 'common_bad_world_rows': len(common)})
    _save(output/'execution_events.json', events)
    print(json.dumps({key: value for key,value in summary.items() if key != 'hardest_world_all_designs_common_bound'}, ensure_ascii=True))
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT/'outputs/gaussian_information_capacity_diagnostic')
    run(parser.parse_args().output)
