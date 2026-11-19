"""Optimistic quality limits from the remaining radial critical-value bracket.

This is a truth-assisted diagnostic, not a calibrated recommendation method.
"""
from fractions import Fraction as F
import time

from .certified_numeric import Interval
from .budget_hypervolume import optimal_hypervolume
from .radial_recommendation import prepare_margins
from .run_regression_lr import public_model, snapshot
from .run_radial_performance import ROOT, OLD, CALIBRATION, read, save


def run():
    output = ROOT/'outputs/radial_performance/remaining_precision_diagnostic.json'
    if output.exists():
        raise FileExistsError(output)
    start = time.perf_counter()
    public = public_model(read(OLD/'public_model.json'))
    geometry = read(CALIBRATION/'geometry.json')
    calibration = read(CALIBRATION/'result.json')
    lower = F(calibration['final_bracket']['lower_exact'])
    if F(calibration['final_bracket']['lower_cdf_interval'][1]) >= F(19,20):
        raise ValueError('The saved critical lower endpoint is not proved below target')
    margins = prepare_margins(public, geometry['h_exact'], lower)
    observed = read(ROOT/'outputs/radial_performance/results.json')
    worlds = read(OLD/'evaluation_inputs/geometry.json')['worlds']
    rows = []
    for observed_row in observed:
        world, replication = observed_row['world_index'], observed_row['replication']
        statistics = snapshot(read(OLD/'worlds'/f'world{world}'/'statistics'/f'rep{replication:02d}_full_domain_n3125.json'))
        scale = (statistics['sse']/3119).sqrt()
        possible = []
        for key, (phi, offset, margin) in enumerate(zip(public.features, public.offsets, margins)):
            mean = sum((x*b for x,b in zip(phi,statistics['coefficient_intervals'])), Interval.point(offset))
            if (mean+margin*scale).lo <= 0:
                possible.append(key)
        truth = worlds[world]
        feasible = set(truth['feasible_keys'])
        maximum, _ = optimal_hypervolume(public.objectives, [k for k in possible if k in feasible], public.capacity)
        optimum = F(truth['optimum_lower_exact'])
        if maximum < F(observed_row['radial']['feasible_hypervolume_exact']):
            raise ArithmeticError('An optimistic quality bound excluded an attained result')
        rows.append({'world_index': world, 'replication': replication,
            'potentially_acceptable_designs': len(possible), 'optimistic_safe_relative_hypervolume_exact': str(maximum/optimum),
            'could_reach_quality': {rho: maximum >= F(rho)*optimum for rho in ('1/2','4/5','9/10','1')},
            'observed_safe_quality_success': observed_row['radial']['safe_quality_success']})
        if len(rows) % 64 == 0:
            print({'diagnostic_rows': len(rows), 'seconds': time.perf_counter()-start}, flush=True)
    cells = []
    for world in range(3):
        chosen = [x for x in rows if x['world_index'] == world]
        cells.append({'world_index': world, 'replications': len(chosen),
            'maximum_possible_success_counts': {rho: sum(x['could_reach_quality'][rho] for x in chosen) for rho in ('1/2','4/5','9/10','1')},
            'observed_success_counts': {rho: sum(x['observed_safe_quality_success'][rho] for x in chosen) for rho in ('1/2','4/5','9/10','1')}})
    record = {'status': 'completed', 'lower_critical_exact': str(lower), 'rows': rows, 'cells': cells,
        'diagnostic_risk_expressions_evaluated': len(rows)*len(public.features), 'new_simulation_evaluations': 0,
        'seconds': time.perf_counter()-start,
        'interpretation': 'For any further refinement of this radial critical bracket, potential acceptance is a superset. Truth-assisted maximum safe hypervolume bounds possible safe quality from above; it is not an attained recommendation or a valid lower-critical confidence band.'}
    save(output, record)
    print({key: record[key] for key in ('status','cells','seconds')}, flush=True)


if __name__ == '__main__':
    run()
