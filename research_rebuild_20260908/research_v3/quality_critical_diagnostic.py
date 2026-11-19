"""Truth-assisted bounds on the critical value permitting a useful safe portfolio."""
from fractions import Fraction as F
import time

from .budget_hypervolume import optimal_hypervolume
from .certified_numeric import Interval
from .regression_information import Z_PLUS
from .run_regression_lr import public_model, snapshot
from .run_radial_performance import ROOT, OLD, CALIBRATION, read, save


def quality_threshold(objectives, thresholds, feasible, target, capacity=3):
    """Enclose max_A min_x(tau_x) over safe portfolios with HV(A)>=target."""
    ordered = sorted(feasible, key=lambda k: (-thresholds[k][1], k))
    values = {}

    def value(last):
        if last not in values:
            values[last] = optimal_hypervolume(objectives, ordered[:last+1], capacity)
        return values[last]

    left, right = 0, len(ordered)-1
    if right < 0 or value(right)[0] < target:
        raise ValueError('No feasible portfolio reaches the specified diagnostic target')
    while left < right:
        middle = (left+right)//2
        if value(middle)[0] >= target:
            right = middle
        else:
            left = middle+1
    hv, keys = value(left)
    # Detect a wrong binary-search crossing before using the resulting threshold.
    if hv < target or left > 0 and value(left-1)[0] >= target:
        raise ArithmeticError('Quality threshold is not the first eligible crossing')
    lower, upper = min(thresholds[k][0] for k in keys), thresholds[ordered[left]][1]
    if lower > upper:
        raise ArithmeticError('Inverted safe-portfolio critical interval')
    return {'critical_interval': [str(lower), str(upper)], 'witness_safe_keys': list(keys),
            'witness_hypervolume_exact': str(hv), 'hypervolume_evaluations': len(values)}


def run():
    output = ROOT/'outputs/hemisphere_performance/quality_critical_diagnostic.json'
    if output.exists():
        raise FileExistsError(output)
    started = time.perf_counter()
    public = public_model(read(OLD/'public_model.json'))
    geometry = read(CALIBRATION/'geometry.json')
    a = [Interval.point(F(h)).sqrt() for h in geometry['h_exact']]
    worlds = read(OLD/'evaluation_inputs/geometry.json')['worlds']
    calibration = read(ROOT/'outputs/hemisphere_calibration/result.json')
    critical = F(calibration['final_upper_exact'])
    bracket_lower = F(calibration['final_bracket']['lower_exact'])
    rows = []
    for world in range(3):
        truth = worlds[world]
        target = F(9,10)*F(truth['optimum_lower_exact'])
        for replication in range(64):
            stats = snapshot(read(OLD/'worlds'/f'world{world}'/'statistics'/f'rep{replication:02d}_full_domain_n3125.json'))
            scale = (stats['sse']/3119).sqrt()
            thresholds = []
            for phi, offset, relative_scale, mean_scale in zip(public.features, public.offsets, public.scales, a):
                mean = sum((x*b for x,b in zip(phi,stats['coefficient_intervals'])), Interval.point(offset))
                threshold = -(mean/scale+Z_PLUS*relative_scale)/mean_scale
                thresholds.append((F(threshold.lo),F(threshold.hi)))
            row = quality_threshold(public.objectives, thresholds, truth['feasible_keys'], target, public.capacity)
            upper = F(row['critical_interval'][1])
            rows.append(row | {'world_index': world, 'replication': replication,
                'necessary_reduction_from_current_upper_exact': str(max(F(0),critical-upper)),
                'impossible_within_remaining_calibration_bracket': upper < bracket_lower})
        print({'world': world, 'diagnostic_rows': len(rows), 'seconds': time.perf_counter()-started}, flush=True)
    cells = []
    for world in range(3):
        chosen = [x for x in rows if x['world_index'] == world]
        lows = sorted(F(x['critical_interval'][0]) for x in chosen)
        highs = sorted(F(x['critical_interval'][1]) for x in chosen)
        cells.append({'world_index': world, 'replications': len(chosen),
            'median_safe_portfolio_critical_interval': [str((lows[31]+lows[32])/2), str((highs[31]+highs[32])/2)],
            'minimum_upper_critical_exact': str(highs[0]), 'maximum_upper_critical_exact': str(highs[-1]),
            'maximum_possible_successes_by_refining_current_calibration': sum(not x['impossible_within_remaining_calibration_bracket'] for x in chosen),
            'necessary_reduction_for_at_least_half_runs_exact': str(max(F(0), critical-highs[32]))})
    record = {'status': 'completed', 'quality_ratio_exact': '9/10', 'current_critical_exact': str(critical),
        'cells': cells, 'rows': rows, 'new_simulation_evaluations': 0, 'diagnostic_thresholds_computed': 192*3125,
        'hypervolume_evaluations': sum(x['hypervolume_evaluations'] for x in rows),
        'seconds': time.perf_counter()-started,
        'scope': 'Bounds for existence of a safe portfolio attaining the quality target, not a guarantee that the algorithm selects it. Truth-assisted diagnostic; no critical value is changed using these results.'}
    save(output, record)
    print({key: record[key] for key in ('status','cells','seconds')}, flush=True)


if __name__ == '__main__':
    run()
