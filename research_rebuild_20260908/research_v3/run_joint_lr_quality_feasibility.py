"""One fixed saved-statistic quality-enclosure calculation; no truth or responses."""
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path
import time

from .budget_hypervolume import optimal_hypervolume
from .certified_numeric import Interval as I
from .full_domain_lr_information import _calibration
from .joint_lr_quality_bounds import risk_enclosures
from .medium_budget_problem import Z_LOW, Z_HIGH
from .multiple_answer_information import read, save
from .regression_information import RegressionPublicProblem, load_prepared_design

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT/'outputs/model_structure_panel'
SOURCE = ROOT/'outputs/model_structure_development/models/g0_s0/rep00'
OUTPUT = ROOT/'outputs/joint_lr_quality_feasibility'
IDENTITY = {'model_id': 'g0_s0', 'model_index': 0, 'replication': 0, 'budget': 3125}
VARIANCE_BINS = 32
RHO = F(9, 10)


def refinement_diagnostic(public, snapshot, old, rows):
    """Bound the best possible same-region ratio without reading unknown truth."""
    estimates = snapshot['coefficient_intervals']
    variance_mle = snapshot['sse'] / IDENTITY['budget']
    intercept_inside = (public.intercept_bounds[0] <= F(estimates[0].lo)
                        <= F(estimates[0].hi) <= public.intercept_bounds[1])
    variance_inside = (public.variance_bounds[0] <= F(variance_mle.lo)
                       <= F(variance_mle.hi) <= public.variance_bounds[1])
    result = {'mle_intercept_in_public_domain': intercept_inside,
              'mle_variance_in_public_domain': variance_inside,
              'mle_variance_interval': [str(variance_mle.lo), str(variance_mle.hi)],
              'mle_risk_evaluations': 0, 'same_region_refinement_cannot_pass': None}
    if not (intercept_inside and variance_inside):
        return result | {'status': 'mle_membership_not_proved'}
    # The unrestricted MLE is then in C: its LR statistic is exactly zero.
    quantum = F(old['risk_quantum_exact'])
    if (len(old['lower_risk_grid']) != len(public.features)
            or any(v is not None and type(v) is not int for v in old['lower_risk_grid'])):
        raise ValueError('The old supremum lower grid must contain scaled integers or nulls')
    mle_feasible, inner_ceiling = [], []
    root_mle = variance_mle.sqrt()
    root_max = I.point(public.variance_bounds[1]).sqrt()
    for row in rows:
        key = row['key']
        mean = sum((coefficient*feature for coefficient, feature in
                    zip(estimates, public.features[key])), I.point(public.offsets[key]))
        mle_upper = (mean+Z_HIGH*public.scales[key]*root_mle).hi
        row['mle_risk_upper_exact'] = str(F(mle_upper))
        if mle_upper <= 0:
            mle_feasible.append(key)
        numerical_lower = old['lower_risk_grid'][key]
        corrected_lower = None if numerical_lower is None else F(
            (I.point(numerical_lower*quantum)
             -(Z_HIGH-Z_LOW)*public.scales[key]*root_max).lo)
        row['physical_supremum_lower_exact'] = (None if corrected_lower is None
                                                else str(corrected_lower))
        if corrected_lower is None or corrected_lower <= 0:
            inner_ceiling.append(key)
    h_mle, mle_keys = optimal_hypervolume(public.objectives, mle_feasible, public.capacity)
    h_ceiling, ceiling_keys = optimal_hypervolume(public.objectives, inner_ceiling, public.capacity)
    return result | {'status': 'complete_same_region_refinement_bound',
        'mle_risk_evaluations': len(rows), 'mle_feasible_size': len(mle_feasible),
        'inner_ceiling_size': len(inner_ceiling), 'h_mle_exact': str(h_mle),
        'h_inner_ceiling_exact': str(h_ceiling), 'mle_optimizer_keys': list(mle_keys),
        'inner_ceiling_optimizer_keys': list(ceiling_keys),
        'ideal_ratio_upper_exact': str(h_ceiling/h_mle) if h_mle > 0 else None,
        'ideal_ratio_upper': float(h_ceiling/h_mle) if h_mle > 0 else None,
        'same_region_refinement_cannot_pass': h_mle > 0 and h_ceiling < RHO*h_mle,
        'scope': 'A bound on the ideal inner/outer HV ratio for this same confidence region; neither a truth-quality assessment nor a restriction on other regions or methods.'}


def run():
    OUTPUT.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    counts = {'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
              'statistical_fits': 0, 'truth_records_read': 0}
    try:
        record = read(PANEL/'public/s0.json.gz')
        public = RegressionPublicProblem(**{k: record[k] for k in
            ('features', 'scales', 'objectives', 'offsets', 'intercept_bounds', 'variance_bounds', 'capacity')})
        prepared = read(PANEL/'prepared/s0.json.gz')
        design = load_prepared_design(public, prepared)
        statistics = read(SOURCE/'statistics.json')
        old = read(SOURCE/'joint_likelihood.json.gz')
        calibration = read(ROOT/'outputs/full_domain_budget_performance/calibration.json')['3125']
        critical = _calibration(calibration, design)
        if (any(statistics[k] != value or old[k] != value for k, value in IDENTITY.items())
                or design.sampling_keys != tuple(range(3125))
                or statistics['public_identity'] != public.public_identity
                or old['public_identity'] != public.public_identity
                or statistics['prepared_identity'] != prepared['prepared_identity']
                or F(old['critical_upper_exact']) != critical
                or old['coefficient_estimate_intervals'] != statistics['coefficient_estimate_intervals']
                or old['sse_interval'] != statistics['sse_interval']):
            raise ValueError('The saved statistics, old upper bound, and calibrated LR region differ')
        if (old['empty_parameter_intersection'] or old['numerical_abstention']
                or len(old['upper_risk_grid']) != 3125):
            raise ValueError('The requested old full-domain upper bound is unavailable')
        snapshot = {'coefficient_intervals': tuple(I(*(Decimal(v) for v in pair))
                    for pair in statistics['coefficient_estimate_intervals']),
                    'sse': I(*(Decimal(v) for v in statistics['sse_interval']))}
        tick = time.perf_counter()
        enclosure = risk_enclosures(public, snapshot, design, critical, variance_bins=VARIANCE_BINS)
        counts.update(enclosure_seconds=time.perf_counter()-tick,
                      radius_evaluations=enclosure['radius_evaluations'],
                      support_evaluations=enclosure['support_evaluations'],
                      risk_directions=len(enclosure['rows']))
        summary = dict(IDENTITY, status=enclosure['status'], variance_bins=VARIANCE_BINS,
            critical_exact=str(critical), rho_exact=str(RHO),
            region_status=('proved_empty' if enclosure['empty_parameter_intersection'] else
                           'numerically_unresolved' if enclosure['numerical_abstention'] else 'not_proved_empty'),
            empty_parameter_intersection=enclosure['empty_parameter_intersection'],
            numerical_abstention=enclosure['numerical_abstention'],
            retained_variance_bins=enclosure['retained_variance_bins'],
            excluded_variance_bins=enclosure['excluded_variance_bins'],
            inner_size=None, outer_size=None, h_inner_exact=None, h_outer_exact=None,
            h_ratio_exact=None, quality_criterion_met=None,
            source_statistics=str((SOURCE/'statistics.json').relative_to(ROOT)),
            source_old_upper=str((SOURCE/'joint_likelihood.json.gz').relative_to(ROOT)),
            scope='One saved-data computability diagnostic. The .9 criterion is a same-region quality-release condition, not a truth evaluation or an independent confirmation.')
        if enclosure['rows']:
            quantum = F(old['risk_quantum_exact'])
            if quantum <= 0 or any(type(value) is not int for value in old['upper_risk_grid']):
                raise ValueError('The old upper-risk grid must contain rationally scaled integers')
            for row in enclosure['rows']:
                row['new_upper_exact'] = row['risk_upper_exact']
                old_upper = old['upper_risk_grid'][row['key']] * quantum
                row['old_upper_exact'] = str(old_upper)
                row['risk_upper_exact'] = str(min(old_upper, F(row['new_upper_exact'])))
                if F(row['risk_lower_exact']) > F(row['risk_upper_exact']):
                    raise ArithmeticError('Physical lower/upper bounds conflict on the requested LR region')
            inner = [row['key'] for row in enclosure['rows'] if F(row['risk_upper_exact']) <= 0]
            outer = [row['key'] for row in enclosure['rows'] if F(row['risk_lower_exact']) <= 0]
            h_inner, inner_keys = optimal_hypervolume(public.objectives, inner, public.capacity)
            h_outer, outer_keys = optimal_hypervolume(public.objectives, outer, public.capacity)
            summary.update(inner_size=len(inner), outer_size=len(outer),
                h_inner_exact=str(h_inner), h_outer_exact=str(h_outer),
                h_ratio_exact=str(h_inner/h_outer) if h_outer > 0 else None,
                h_ratio=float(h_inner/h_outer) if h_outer > 0 else None,
                inner_optimizer_keys=list(inner_keys), outer_optimizer_keys=list(outer_keys),
                quality_criterion_met=h_outer > 0 and h_inner >= RHO*h_outer,
                old_upper_tighter_directions=sum(F(r['old_upper_exact']) < F(r['new_upper_exact']) for r in enclosure['rows']))
            if not summary['quality_criterion_met']:
                diagnostic = refinement_diagnostic(public, snapshot, old, enclosure['rows'])
                summary['same_region_refinement_diagnostic'] = diagnostic
                counts['mle_risk_evaluations'] = diagnostic['mle_risk_evaluations']
                if diagnostic['mle_intercept_in_public_domain'] and diagnostic['mle_variance_in_public_domain']:
                    summary['region_status'] = 'nonempty_by_mle_membership'
        save(OUTPUT/'risk_enclosures.json.gz', dict(IDENTITY, **enclosure))
        counts['elapsed_seconds'] = time.perf_counter()-started
        summary['counts'] = counts
        save(OUTPUT/'summary.json', summary)
        print({k: summary.get(k) for k in ('status', 'inner_size', 'outer_size', 'h_inner_exact',
            'h_outer_exact', 'h_ratio', 'quality_criterion_met', 'region_status', 'counts')}, flush=True)
        return summary
    except BaseException as error:
        save(OUTPUT/'failure.json', dict(IDENTITY, exception=type(error).__name__, message=str(error),
             counts=counts, elapsed_seconds=time.perf_counter()-started))
        raise


if __name__ == '__main__':
    run()
