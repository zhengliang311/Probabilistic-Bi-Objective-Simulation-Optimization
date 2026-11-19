"""Run the predeclared 60-case analytical attainable-success comparison."""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import platform
import time

from .attainment_distributions import Z_PLUS,verified_single_look_constants
from .attainment_geometry import AttainmentGeometry
from .constructive_attainment import integrate_success
from .location_scale_problem import make_location_scale_problem


ROOT=Path(__file__).resolve().parents[1]
OLD_INFO=Path('outputs/gaussian_information_capacity_diagnostic')
BUDGETS=(12,24,32)
TARGETS=(F(1,2),F(4,5),F(9,10),F(1))


def _save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _decimal(value,*,upper=False,places=6):
    value=F(value);scale=10**places
    integer=-((-value.numerator*scale)//value.denominator) if upper else value.numerator*scale//value.denominator
    return f'{integer//scale}.{integer%scale:0{places}d}'


def _curve_signature(curve):
    data=[[[str(line[key]) for key in ('left','right','intercept','slope')],line['design_key']] for line in curve['segments']]
    return hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()


def run(output):
    output=Path(output).resolve()
    if not output.is_relative_to((ROOT/'outputs').resolve()):
        raise ValueError('A new output directory under the research outputs directory is required')
    if output.exists():
        raise FileExistsError('An existing analytical study cannot be replaced')
    started=time.perf_counter()
    output.mkdir(parents=True)
    (output/'integration_records').mkdir()
    sources=['research_v3/run_constructive_attainment.py','research_v3/constructive_attainment.py',
             'research_v3/attainment_distributions.py','research_v3/attainment_geometry.py',
             'research_v3/fixed_look_attainment_decision.py','research_v3/continuous_quality_bounds.py',
             'research_v3/certified_numeric.py','research_v3/location_scale_reference.py',
             'research_v3/location_scale_problem.py','Research_Plan_v3.3.md',
             'reviews/constructive_attainment_study_specification.md',
             (OLD_INFO/'point_quality.json').as_posix(),(OLD_INFO/'quality_success_bounds.json').as_posix(),
             (OLD_INFO/'common_bad_world_bounds.json').as_posix()]
    hashes={}
    for relative in sources:
        original=ROOT/relative;snapshot=output/'source_snapshot'/relative
        snapshot.parent.mkdir(parents=True,exist_ok=True)
        snapshot.write_bytes(original.read_bytes())
        hashes[relative]=_hash(original)
    problem=make_location_scale_problem()
    order=tuple(sorted(problem.keys,key=lambda key:(problem.standard_deviations[key]**2,key)))
    protocol={'analysis':'constructive fixed-endpoint Gaussian attainment compared with existing information bounds',
              'source_hashes':hashes,'source_worlds':[list(map(str,p)) for p in problem.corner_parameters],
              'budgets':list(BUDGETS),'relative_targets':list(map(str,TARGETS)),
              'expected_quality_rows':48,'expected_nonempty_rows':12,'sampling_order':list(order),
              'theta_bounds':list(map(str,problem.theta_bounds)),
              'variance_multiplier_bounds':list(map(str,problem.variance_multiplier_bounds)),
              'beta':str(problem.minimum_probability),'capacity':problem.capacity,'z_plus':str(Z_PLUS),
              'single_look_one_sided_error':'1/40','single_look_joint_error_bound':'1/20',
              'critical_degrees':[11,23,31],'precision_digits':80,'tail_cutoff':'256',
              'max_leaves_per_integral':4096,'absolute_probability_tolerance':'1/1000000',
              'split_rule':'largest leaf integral uncertainty; smaller left endpoint breaks ties',
              'integration_rule':'exact smooth partition; outward midpoint second derivative remainder intersected with conditional range times chi-square mass',
              'tail_rule':'unprocessed success mass [0, reliable chi-square tail upper]',
              'memoization':'identical exact boundary function, source parameter, precision and fixed endpoint reuse one integral; all 60 comparison identities remain',
              'actual_decision':'exact radical comparison of clipped fixed-look upper limits and the same rational z_plus; cardinality-three hypervolume maximization; nonempty tie if accepted set is nonempty',
              'observed_response_files_read':[],'new_simulation_calls':0,'independent_confirmation_samples':0,
              'scope':'ideal exact Gaussian responses, known deterministic objectives and known mean/relative-scale functions; separate fixed-look rules, not joint coverage across N',
              'python_version':platform.python_version()}
    _save(output/'protocol.json',protocol)
    events=output/'execution_events.jsonl'

    def event(name,**extra):
        with events.open('a',encoding='utf-8') as handle:
            handle.write(json.dumps({'event':name,**extra},ensure_ascii=False)+'\n')

    event('protocol_saved',sha256=_hash(output/'protocol.json'))
    point_data=_read(ROOT/OLD_INFO/'point_quality.json')
    world_data=point_data['source_worlds']
    if [row['world'] for row in world_data]!=list(range(4)) or [row['parameter'] for row in world_data]!=protocol['source_worlds']:
        raise ValueError('The earlier analytical source worlds differ from the fixed original panel')
    h0={row['world']:F(row['quality']['quality_upper_bound_exact']) for row in world_data}
    if any(value<=0 for value in h0.values()):
        raise ValueError('The predeclared relative-quality panel requires positive source optima')
    for row in world_data:
        if row['quality']['quality_upper_bound_exact']!=row['quality']['cover_optimum_lower_bound_exact']:
            raise ValueError('This execution requires the previously resolved exact source optima')
    quality_info=_read(ROOT/OLD_INFO/'quality_success_bounds.json')
    nonempty_info=_read(ROOT/OLD_INFO/'common_bad_world_bounds.json')
    upper_quality={(row['world'],row['budget'],row['rho']):F(row['inversion']['success_probability_upper_exact']) for row in quality_info}
    upper_nonempty={(row['world'],row['budget']):F(row['inversion']['success_probability_upper_exact']) for row in nonempty_info}
    if len(quality_info)!=48 or set(upper_quality)!={(w,n,str(r)) for w in range(4) for n in BUDGETS for r in TARGETS}:
        raise ValueError('The earlier 48 quality upper bounds are incomplete or duplicated')
    if len(nonempty_info)!=12 or set(upper_nonempty)!={(w,n) for w in range(4) for n in BUDGETS}:
        raise ValueError('The earlier 12 nonempty upper bounds are incomplete or duplicated')
    constants={str(degrees):verified_single_look_constants(degrees) for degrees in (11,23,31)}
    _save(output/'constants.json',constants)
    thresholds=sorted({h0[world]*rho for world in range(4) for rho in TARGETS})
    geometry=AttainmentGeometry(problem.means,problem.standard_deviations,problem.objectives,thresholds,
                               z_plus=Z_PLUS,capacity=problem.capacity)
    curve_by_id={'nonempty':geometry.nonempty_curve()}
    id_by_threshold={h:f'quality_{index:03d}' for index,h in enumerate(thresholds)}
    curve_by_id.update({id_by_threshold[h]:geometry.quality_curve(h) for h in thresholds})
    _save(output/'geometry.json',{'geometry':geometry.as_dict(),
                                 'named_curves':[{'curve_id':key,'curve':curve.as_dict()} for key,curve in curve_by_id.items()]})
    event('public_geometry_and_constants_saved',geometry_sha256=_hash(output/'geometry.json'),constants_sha256=_hash(output/'constants.json'))
    results=[];integrals={};integral_paths={};counter=0
    for world,(theta,variance) in enumerate(problem.corner_parameters):
        for budget in BUDGETS:
            keys=order[:budget]
            precision=sum((1/problem.standard_deviations[key]**2 for key in keys),F(0))
            for rho in (None,*TARGETS):
                curve_id='nonempty' if rho is None else id_by_threshold[h0[world]*rho]
                curve=curve_by_id[curve_id]
                signature=_curve_signature(curve)
                memo_key=(world,budget,signature)
                if memo_key not in integrals:
                    integral_id=f'integral_{counter:03d}';counter+=1
                    t0=time.perf_counter()
                    integral=integrate_success(curve,theta=theta,variance=variance,precision=precision,degrees=budget-1,
                        theta_min=problem.theta_bounds[0],theta_max=problem.theta_bounds[1],
                        variance_min=problem.variance_multiplier_bounds[0],variance_max=problem.variance_multiplier_bounds[1],
                        cutoff=F(256),max_leaves=4096,tolerance=F(1,10**6))
                    integral_path=f'integration_records/{integral_id}.json'
                    record={'integral_id':integral_id,'world':world,'budget':budget,'source_parameter':[str(theta),str(variance)],
                            'precision':str(precision),'sampling_keys':list(keys),'curve_id':curve_id,'curve_signature':signature,
                            'constants_key':str(budget-1),'elapsed_seconds':time.perf_counter()-t0,'integration':integral}
                    _save(output/integral_path,record)
                    integrals[memo_key]=record;integral_paths[integral_id]=integral_path
                    event('integral_saved',integral_id=integral_id,path=integral_path,sha256=_hash(output/integral_path))
                    print(json.dumps({'integral':integral_id,'world':world,'N':budget,'curve':curve_id,
                                      'leaves':integral['leaves'],'converged':integral['converged'],
                                      'L_display':_decimal(integral['integral_interval'][0]),
                                      'seconds':round(record['elapsed_seconds'],3)}),flush=True)
                record=integrals[memo_key];integral=record['integration']
                upper=upper_nonempty[world,budget] if rho is None else upper_quality[world,budget,str(rho)]
                lower=F(integral['actual_safe_success_probability_lower_exact'])
                if lower>upper:
                    raise ArithmeticError('The constructive lower bound exceeds the independently saved information upper bound')
                results.append({'world':world,'budget':budget,'kind':'nonempty' if rho is None else 'quality',
                                'rho':None if rho is None else str(rho),'source_parameter':[str(theta),str(variance)],
                                'h0_upper_exact':str(h0[world]),'geometric_threshold_exact':None if rho is None else str(h0[world]*rho),
                                'curve_id':curve_id,'integral_id':record['integral_id'],'integral_path':integral_paths[record['integral_id']],
                                'precision':str(precision),'sampling_keys':list(keys),'constants_key':str(budget-1),
                                'coverage_event_probability_interval':integral['integral_interval'],
                                'safe_event_success_lower':str(lower),'information_success_upper':str(upper),
                                'attainability_gap':str(upper-lower),'converged':integral['converged'],
                                'integral_width_exact':integral['integral_width_exact'],'leaves':integral['leaves']})
    assert len(results)==60 and sum(row['kind']=='quality' for row in results)==48
    _save(output/'results.json',results)
    summary={'rows':60,'quality_rows':48,'nonempty_rows':12,'unique_integrals':len(integrals),
             'converged_rows':sum(row['converged'] for row in results),
             'unconverged_rows':sum(not row['converged'] for row in results),
             'converged_unique_integrals':sum(row['integration']['converged'] for row in integrals.values()),
             'positive_lower_bound_rows':sum(F(row['safe_event_success_lower'])>0 for row in results),
             'total_unique_final_leaves':sum(row['integration']['leaves'] for row in integrals.values()),
             'maximum_unique_final_leaves':max(row['integration']['leaves'] for row in integrals.values()),
             'max_interval_width_exact':str(max(F(row['integral_width_exact']) for row in results)),
             'new_simulation_calls':0,'new_raw_calls':0,'replayed_response_calls':0,'external_evaluation_calls':0,
             'independent_confirmation_samples':0,'elapsed_seconds':time.perf_counter()-started,
             'results_sha256':_hash(output/'results.json'),
             'interpretation':'L is a valid procedure success lower bound; I_upper concerns only coverage-and-attainment; U is the existing all-algorithm information bound; neither interval proves general optimality',
             'scope':'same public Gaussian problem and original four parameter worlds; three separate single-look procedures'}
    _save(output/'summary.json',summary)
    event('all_results_saved',rows=len(results),results_sha256=_hash(output/'results.json'),summary_sha256=_hash(output/'summary.json'))
    lines=['# Constructive attainment and available-information bounds','',
           'All 60 comparisons use the original public model. No simulated responses were generated or replayed.',
           'L is rounded down, U is rounded up to six decimals. I is the numerical interval for coverage AND attainment, not the interval of the full success probability.',
           'Each N defines a separate fixed-endpoint procedure with two one-sided errors of 1/40. No joint guarantee across the three N values is asserted.','',
           '| World | N | Event / relative target | Procedure lower L | Information upper U | Integral width | Converged |',
           '|---|---:|---|---:|---:|---:|---|']
    for row in results:
        lines.append(f"| {row['world']} | {row['budget']} | {row['rho'] or 'nonempty'} | {_decimal(row['safe_event_success_lower'])} | {_decimal(row['information_success_upper'],upper=True)} | {float(F(row['integral_width_exact'])):.3e} | {row['converged']} |")
    lines += ['',f"{summary['converged_rows']} of 60 numerical intervals met the predeclared tolerance; {summary['unique_integrals']} distinct integrals were evaluated.",
              'Reuse of identical exact integrals does not remove any comparison or create independent trials.',
              'These are conditional analytical conclusions for the stated Gaussian model and observation restriction. The old two-look baseline and mixture predictor were not changed.',
              'All zero bounds, information upper bounds equal to one, and nonconverged intervals remain in the table.','']
    (output/'REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=True),flush=True)
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/constructive_attainment_diagnostic')
    run(parser.parse_args().output)
