"""Independent preparation/results audit, with no production math imports.

Exact public matrices and saved-response WLS statistics; independent 90-digit
slab support and all risk grids; integer portfolio enumeration and raw events.
High-precision comparisons are implementation cross-checks, not outward proofs.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product
from math import lcm, isclose, isfinite, fsum, sqrt
from pathlib import Path
import argparse
import datetime
import hashlib
import importlib.util
import json
import time

import mpmath as mp
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'outputs/medium_budget_development'
ARMS = ('known_slopes_ellipsoid', 'unknown_slopes_ellipsoid')
BUDGETS = (60, 240, 960)
RHOS = ('1/2', '4/5', '9/10', '1')
mp.mp.dps = 90


class AuditUnresolved(Exception):
    """An audit comparison needs refinement; it is not a producer error."""


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode()).hexdigest()


def pair(serial):
    a, b = map(F, serial)
    assert a <= b
    return a, b


def mid(serial):
    a, b = pair(serial)
    return (a + b) / 2


def m(value):
    value = F(value)
    return mp.mpf(value.numerator) / value.denominator


def contains_exact(serial, exact):
    a, b = pair(serial)
    assert a <= exact <= b, (serial, str(exact))


def contains_mp(serial, exact):
    a, b = pair(serial)
    assert m(a) - mp.mpf('1e-80') <= exact <= m(b) + mp.mpf('1e-80'), serial


def close(a, b):
    assert isclose(float(a), float(b), rel_tol=2e-11, abs_tol=3e-13), (a, b)


def hv(objectives, keys):
    return sum(((-1) ** (len(group) + 1)
                * (1 - max(objectives[k][0] for k in group))
                * (1 - max(objectives[k][1] for k in group))
                for size in range(1, len(keys) + 1) for group in combinations(keys, size)), F(0))


_spec = importlib.util.spec_from_file_location('independent_integer_portfolios',
    ROOT / 'reviews/audit_medium_budget_pre_execution.py')
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)
optimum = _legacy.optimum


def preparation(source):
    protocol, ready, models, designs, calibration, information, prior = (
        read(source / name) for name in ('protocol.json', 'ready.json', 'public_models.json',
        'prepared_designs.json', 'calibration.json', 'information.json', 'prior_reference.json'))
    public_audit = read(ROOT / 'reviews/regression_public_design_independent_audit.json')
    assert public_audit['status'] == 'passed'
    previous_audit=read(ROOT/'reviews/medium_budget_output_independent_audit.json')
    assert previous_audit['status']=='passed'
    assert sha(OLD/'events.jsonl')==previous_audit['events_sha256']
    assert sha(OLD/'ready.json')==previous_audit['ready_sha256']
    assert sha(OLD/'summary.json')==previous_audit['summary_sha256']
    for name,value in previous_audit['prepared_input_hashes'].items(): assert sha(OLD/name)==value
    assert sha(ROOT/'reviews/audit_medium_budget_pre_execution.py')==previous_audit['audit_source_hashes']['reviews/audit_medium_budget_pre_execution.py']
    assert protocol['new_source_hashes'] == ready['new_source_hashes']
    assert protocol['source_hashes'] == ready['old_source_hashes']
    for name, value in ready['new_source_hashes'].items():
        assert sha(ROOT / name) == sha(source / 'source_snapshot' / name) == value, name
    for name, value in ready['old_source_hashes'].items():
        assert sha(OLD / name) == value, name
        if name != 'events.jsonl':
            assert sha(source / 'source_inputs' / name) == value, name
    for name, value in ready['input_hashes'].items():
        assert sha(source / name) == value, name
    old_protocol = read(source / 'source_inputs/protocol.json')
    assert public_audit['source_hashes']['outputs/medium_budget_development/protocol.json'] == sha(OLD / 'protocol.json')
    assert protocol['arms'] == list(ARMS) and protocol['budgets'] == list(BUDGETS)
    assert protocol['seeds'] == list(range(64)) and protocol['rhos'] == list(RHOS)
    assert protocol['order'] == old_protocol['order']
    assert sorted(protocol['order']) == list(range(3125))
    assert protocol['worlds'] == [['-1/20', '1'], ['1/10', '1'], ['1/5', '1']]
    assert protocol['risk_quantum_exact'] == '1/1000000000000'
    assert protocol['expected_source_runs'] == 192 and protocol['expected_new_recommendations'] == 1152
    assert protocol['expected_formal_response_records_read'] == 184320
    assert protocol['expected_new_simulator_calls'] == 0
    assert protocol['prior_root_log_format_preview_response_records'] == 60
    assert ready['formal_response_records_parsed_by_prepare'] == 0
    controls = tuple(product(range(5), repeat=5))
    assert tuple(map(tuple, old_protocol['public_problem']['controls'])) == controls
    means = tuple(F(-100 + 3*a - 6*r - 5*b - 4*d - 3*h, 200) for a, r, b, d, h in controls)
    scales = tuple(F(208 + 4*a - a*a - 8*r - 6*b - 7*d - 4*h, 400) for a, r, b, d, h in controls)
    objectives = tuple((F(24 + 55*a + 12*r + 8*b + 8*d + 6*h, 400),
                        F(244 - 55*a + 8*r + 12*b + 6*d + 8*h, 400)) for a, r, b, d, h in controls)
    assert tuple(map(F, old_protocol['public_problem']['means'])) == means
    assert tuple(map(F, old_protocol['public_problem']['scales'])) == scales
    public_rows = {row['budget']: row for row in public_audit['budgets']}
    inf_index = {(row['arm'], row['budget']): row for row in information}
    output = {}
    coefficient_checks = cdf_checks = 0
    for arm, rank in zip(ARMS, (1, 6)):
        model = models[arm]
        assert digest({key: value for key, value in model.items() if key != 'public_identity'}) == model['public_identity']
        features = tuple(tuple(map(F, row)) for row in model['features'])
        offsets = tuple(map(F, model['offsets']))
        expected_features = tuple((F(1),) if rank == 1 else (F(1), *(F(x, 4) for x in row)) for row in controls)
        assert features == expected_features
        assert offsets == (tuple(x + F(1, 2) for x in means) if rank == 1 else (F(0),) * 3125)
        assert tuple(map(F, model['scales'])) == scales
        assert tuple(tuple(map(F, row)) for row in model['objectives']) == objectives
        assert model['intercept_bounds'] == ['-7/10', '-1/5'] and model['variance_bounds'] == ['1/2', '8/5']
        assert model['regression_rank'] == rank and model['capacity'] == 3
        assert model['slope_domain'] == ('R^5' if rank == 6 else 'no_unknown_slope')
        output[arm] = {}
        for n in BUDGETS:
            row, cal = designs[arm][str(n)], calibration[arm][str(n)]
            assert row['prepared_identity'] == digest({k: v for k, v in row.items() if k != 'prepared_identity'})
            assert row['public_identity'] == model['public_identity']
            assert row['sampling_keys'] == protocol['order'][:n]
            assert row['sample_size'] == n and row['regression_rank'] == rank and row['degrees'] == n - rank
            assert row['geometry_columns'] == ['leverage', 'intercept_covariance', 'slope_leverage', 'conditional_leverage']
            gram = tuple(tuple(map(F, values)) for values in row['precision_matrix_exact'])
            inverse = tuple(tuple(map(F, values)) for values in row['inverse_precision_exact'])
            precision = F(public_rows[n]['precision_exact'])
            if rank == 1:
                assert gram == ((precision,),) and inverse == ((1 / precision,),)
            else:
                assert gram == tuple(tuple(map(F, values)) for values in public_rows[n]['p6_gram_exact'])
                assert inverse == tuple(tuple(map(F, values)) for values in public_rows[n]['p6_inverse_gram_exact'])
            geometry = tuple(tuple(map(F, values)) for values in row['design_geometry_exact'])
            assert len(geometry) == 3125
            inv_den = lcm(*(value.denominator for values in inverse for value in values))
            inv_int = [[int(value*inv_den) for value in values] for values in inverse]
            for key, phi in enumerate(features):
                ints = [int(4*value) for value in phi]
                h = F(sum(ints[i]*inv_int[i][j]*ints[j] for i in range(rank) for j in range(rank)),16*inv_den)
                w = F(sum(inv_int[0][j]*ints[j] for j in range(rank)),4*inv_den)
                sh = F(sum(ints[i]*inv_int[i][j]*ints[j] for i in range(1,rank) for j in range(1,rank)),16*inv_den)
                assert geometry[key] == (h, w, sh, h - w*w/inverse[0][0])
                coefficient_checks += 4
            factors = [g[0] for g in geometry]
            inf = inf_index[arm, n]
            assert inf['rank_exact'] == rank and inf['residual_degrees'] == n-rank
            assert F(inf['minimum_prediction_variance_factor_exact']) == min(factors)
            assert F(inf['maximum_prediction_variance_factor_exact']) == max(factors)
            assert F(inf['mean_prediction_variance_factor_exact']) == sum(factors) / 3125
            assert F(inf['sum_observed_normalized_leverages_exact']) == rank
            assert sum(factors[key]/scales[key]**2 for key in row['sampling_keys']) == rank
            close(inf['weighted_design_condition_number_diagnostic'], 1 if rank == 1 else public_rows[n]['whitened_design_condition_2_float'])
            close(inf['variance_estimator_cv'], sqrt(2/(n-rank)))
            assert cal['regression_rank'] == rank and cal['sample_size'] == n and cal['degrees'] == n-rank and cal['verified'] is True
            assert tuple(F(cal[k]) for k in ('mean_error', 'variance_error', 'total_error')) == (F(1,40), F(1,40), F(1,20))
            k, chi, z = (F(cal[key]) for key in ('ellipsoid_coefficient_upper', 'chi_square_lower', 'z_plus'))
            assert z == F('1.281551565545') and k > 0 and chi > 0
            assert pair(cal['ellipsoid_coverage_interval'])[0] >= F(39,40)
            assert pair(cal['chi_square_cdf_interval'])[1] <= F(1,40)
            assert pair(cal['z_plus_cdf_interval'])[0] >= F(9,10)
            with mp.workdps(180):
                if rank == 6:
                    critical = F(cal['f_upper']); assert k == 6 * critical
                    y = 6*critical/(6*critical+n-rank); b = (n-rank)//2
                    exact_cdf = 1 - (1-y)**b * (1+b*y+F(b*(b+1),2)*y*y)
                    contains_exact(cal['f_cdf_interval'], exact_cdf)
                    contains_exact(cal['ellipsoid_coverage_interval'], exact_cdf)
                else:
                    critical = F(cal['student_two_sided_upper']); assert k == critical**2
                    cdf = 1-mp.betainc(mp.mpf(n-rank)/2,mp.mpf(1)/2,0,
                        m(F(n-rank)/(n-rank+critical**2)),regularized=True)/2
                    contains_mp(cal['student_cdf_interval'], cdf)
                    contains_mp(cal['ellipsoid_coverage_interval'], 2*cdf-1)
                contains_mp(cal['chi_square_cdf_interval'], mp.gammainc(mp.mpf(n-rank)/2,0,m(chi)/2,regularized=True))
                contains_mp(cal['z_plus_cdf_interval'], (1+mp.erf(m(z)/mp.sqrt(2)))/2)
            cdf_checks += 4
            output[arm][n] = {'inverse': inverse, 'geometry': geometry, 'features': features,
                             'offsets': offsets, 'k': k, 'chi': chi, 'z': z, 'rank': rank}
    old_geometry = read(source/'source_inputs/geometry.json')
    assert prior['known_slopes'] == old_geometry['prior']
    assert prior['unknown_slopes']['guaranteed_feasible_keys'] == []
    assert F(prior['unknown_slopes']['guaranteed_hypervolume_exact']) == 0
    assert F(13,25)**2 > F(1,5)**2  # z_.9>1 and permitted v=1 at all-zero controls.
    assert F(old_geometry['prior']['optimum_lower_exact']) == F(31707,160000)
    result = {'status': 'passed', 'source_events_sha256': ready['old_source_hashes']['events.jsonl'],
        'prepared_input_hashes': ready['input_hashes'], 'new_source_hashes': ready['new_source_hashes'],
        'old_source_hashes': ready['old_source_hashes'], 'public_models_checked': 2,
        'prepared_matrices_checked': 6, 'all_design_geometry_exact_entries_checked': coefficient_checks,
        'calibration_records_checked': 6, 'calibration_interval_values_checked': cdf_checks,
        'calibration_scope': 'rank-six F CDF exactly rational; other primitive CDF independent 180-digit comparison, not a second outward proof',
        'raw_response_records_read': 0, 'sampler_calls': 0,
        'prior_unknown_slope_safe_designs': 0, 'root_separate_format_preview_records': 60}
    result['independent_reference_hashes']={name:sha(ROOT/name) for name in
        ('reviews/regression_public_design_independent_audit.json','reviews/medium_budget_output_independent_audit.json',
         'reviews/audit_medium_budget_pre_execution.py')}
    return result, {'protocol':protocol, 'ready':ready, 'models':models, 'designs':output,
                    'means':means, 'scales':scales, 'objectives':objectives, 'truth':old_geometry}


def historical_paths(order):
    expected = [(w,s,f'world{w}_seed{s:02d}') for w in range(3) for s in range(64)]
    run_index=0; responses=[]; pending=None; start=1; old_rec=set(); counts=Counter()
    with (OLD/'events.jsonl').open(encoding='utf-8') as handle:
        for line_number, line in enumerate(handle,1):
            event=json.loads(line);kind=event['event'];counts[kind]+=1
            w,s,run_id=expected[run_index]
            assert (event['world_index'],event['seed'],event['run_id'])==(w,s,run_id)
            if kind=='reserved':
                assert pending is None and event['start_index']==len(responses)
                keys=event['keys'];nxt=next(n for n in BUDGETS if n>len(responses))
                assert keys==order[len(responses):len(responses)+len(keys)]
                assert len(keys)==min(64,nxt-len(responses))
                pending=keys
            elif kind=='completed':
                assert pending is not None and event['start_index']==len(responses)
                assert [x['key'] for x in event['responses']]==pending
                for item in event['responses']:
                    value=float.fromhex(item['response_hex'])
                    assert isfinite(value) and value.hex()==item['response_hex']
                    responses.append((item['key'],value))
                pending=None
            elif kind=='recommendation_saved':
                identity=(event['budget'],event['method'])
                assert event['budget']==len(responses) and identity not in old_rec
                assert event['method'] in ('student_chi_square_rectangle','endpoint_noncentral_t_band')
                old_rec.add(identity)
            elif kind=='run_evaluated':
                assert pending is None and len(responses)==960 and len(set(k for k,_ in responses))==960
                assert len(old_rec)==6
                yield {'world_index':w,'seed':s,'run_id':run_id,'responses':responses,
                       'source_first_line':start,'source_last_line':line_number}
                run_index+=1;responses=[];old_rec=set();start=line_number+1
            else:
                raise AssertionError(kind)
    assert run_index==192 and not responses and pending is None and line_number==7488
    assert counts==Counter({'reserved':3072,'completed':3072,'recommendation_saved':1152,'run_evaluated':192})


def exact_statistics(responses, data):
    values=[F.from_float(value) for _,value in responses]
    denominator=lcm(400,*(value.denominator for value in values))
    weights=[1/s**2 for s in data['scales']]
    wd=lcm(*(value.denominator for value in weights))
    iw=[int(value*wd) for value in weights]
    sums={arm:[0]*(1 if arm==ARMS[0] else 6) for arm in ARMS};squares={arm:0 for arm in ARMS}
    result={}
    for n,((key,_),value) in enumerate(zip(responses,values),1):
        for arm in ARMS:
            design=data['designs'][arm][60]
            centered=(value-design['offsets'][key])*denominator
            assert centered.denominator==1
            y=centered.numerator;row=design['features'][key]
            for j,feature in enumerate(row):
                sums[arm][j]+=iw[key]*int(feature*4)*y
            squares[arm]+=iw[key]*y*y
            if n in BUDGETS:
                inverse=data['designs'][arm][n]['inverse'];p=len(inverse)
                rhs=[F(number,4*wd*denominator) for number in sums[arm]]
                coef=tuple(sum(inverse[i][j]*rhs[j] for j in range(p)) for i in range(p))
                sse=F(squares[arm],wd*denominator**2)-sum(rhs[j]*coef[j] for j in range(p))
                assert sse>=0
                result[arm,n]=(coef,sse)
    assert len(result)==6
    return result


@lru_cache(maxsize=None)
def beta_check(value,a,b,target):
    with mp.workdps(75):
        result=mp.betainc(a,b,0,mp.mpf(float(value)),regularized=True)
        assert abs(result-mp.mpf(str(target)))<mp.mpf('3e-11')


def binomial_check(record,count):
    assert record['count']==count
    close(record['proportion'],F(count,64))
    low,high=record['ordinary_unadjusted_95_binomial_reference']
    if count==0: assert low==0
    else: beta_check(low,count,65-count,.025)
    if count==64: assert high==1
    else: beta_check(high,count+1,64-count,.975)


def check_recommendation(rec, arm, n, state, data, numeric):
    coefficients,sse=state
    design=data['designs'][arm][n];rank=design['rank'];nu=n-rank
    assert rec['regression_rank']==rank and rec['budget']==n and rec['degrees']==nu
    assert rec['public_identity']==data['models'][arm]['public_identity']
    assert len(rec['coefficient_estimate_intervals'])==rank
    for serial,value in zip(rec['coefficient_estimate_intervals'],coefficients): contains_exact(serial,value)
    contains_exact(rec['sse_interval'],sse);contains_exact(rec['sse_natural_interval'],sse)
    assert rec['sse_nonnegative_intersection_applied']==(pair(rec['sse_natural_interval'])[0]<0)
    variance=sse/nu;radius=design['k']*variance;raw=sse/design['chi'];used=min(F(8,5),raw)
    for field,value in (('variance_estimate_interval',variance),('ellipsoid_radius_squared_interval',radius),
                        ('variance_upper_uncapped_interval',raw),('variance_upper_used_interval',used)):
        contains_exact(rec[field],value)
    mc=[m(x) for x in coefficients];mr=m(radius);c00=m(design['inverse'][0][0])
    low,high=mp.mpf('-.7'),mp.mpf('-.2')
    ip=mp.sqrt(mr*c00);projection=(mc[0]-ip,mc[0]+ip)
    contains_mp(rec['intercept_projection_interval'],projection[0])
    contains_mp(rec['intercept_projection_interval'],projection[1])
    r2c=radius*design['inverse'][0][0];mu=coefficients[0]
    ie=((F(-7,10)-mu>0 and r2c<(F(-7,10)-mu)**2)
        or (mu-F(-1,5)>0 and r2c<(mu-F(-1,5))**2))
    ve=used<F(1,2)
    # The producer may retain an outer set when interval arithmetic cannot
    # prove exact emptiness. Its recorded empty flag must follow stored bounds.
    proj_lo,proj_hi=pair(rec['intercept_projection_interval'])
    rec_ie=proj_hi<F(-7,10) or proj_lo>F(-1,5)
    rec_ve=pair(rec['variance_upper_used_interval'])[1]<F(1,2)
    assert rec['intercept_intersection_empty']==rec_ie and rec['variance_intersection_empty']==rec_ve
    assert not rec_ie or ie
    assert not rec_ve or ve
    empty=rec_ie or rec_ve
    assert rec['empty_parameter_intersection']==empty
    if not empty and (ie or ve):
        numeric['retained_outer_set_exact_emptiness_unresolved_records']+=1
    assert F(rec['risk_quantum_exact'])==F(1,10**12)
    grid=rec['upper_risk_grid'];assert all(type(x) is int for x in grid)
    if empty:
        assert not grid and not rec['accepted_keys'] and not rec['recommended_keys']
        assert rec['upper_risk_grid_status']=='empty_parameter_intersection_no_numeric_grid'
        assert not rec['support_branch_counts']
        return 0
    assert len(grid)==3125 and rec['upper_risk_grid_status']=='full_domain'
    mandatory=Counter();possible=Counter();z=m(design['z']);sd=mp.sqrt(m(used));scale=10**12
    prepared=numeric['prepared_mp'][arm,n]
    for key,(phi,h,w,sh,ch,offset,s) in enumerate(prepared):
        mean=mp.fsum(x*y for x,y in zip(phi,mc))
        outer=mean+mp.sqrt(mr*h)
        prior=high+mp.fsum(x*y for x,y in zip(phi[1:],mc[1:]))+mp.sqrt(mr*sh)
        if rank==1 or sh==0:
            support=min(outer,prior);branch='intercept_only_exact'
        else:
            opt=mc[0]+w*mp.sqrt(mr/h)
            if low<=opt<=high:
                support=outer;branch='unrestricted_optimum_inside_slab'
            else:
                face=high if opt>high else low
                remaining=mr-(face-mc[0])**2/c00
                if remaining>=0:
                    support=mean+w/c00*(face-mc[0])+mp.sqrt(ch*remaining)
                    branch='upper_slab_face' if face==high else 'lower_slab_face'
                else:
                    support=min(outer,prior);branch='conservative_prior_cauchy_outer'
        risk=offset+support+z*s*sd
        outer_risk=offset+min(outer,prior)+z*s*sd
        scaled=risk*scale;expected=int(mp.ceil(scaled));outer_expected=int(mp.ceil(outer_risk*scale))
        labels=set()
        if grid[key]==expected: labels.add(branch)
        if rank==6 and sh>0 and grid[key]==outer_expected:
            labels.add('conservative_prior_cauchy_outer')
        if not labels:
            if m(F(grid[key],scale))>=risk-mp.mpf('1e-70'):
                raise AuditUnresolved(('conservative_ceil_disagreement',rec['run_id'],arm,n,key,
                                      grid[key],expected,outer_expected))
            raise AssertionError(('potential_risk_underbound_numeric_disagreement',rec['run_id'],arm,n,key,
                                  grid[key],expected,mp.nstr(risk,60)))
        if len(labels)==1: mandatory.update(labels)
        possible.update(labels)
        if grid[key]!=expected: numeric['alternative_conservative_grid_matches']+=1
        gap=min(abs(scaled-mp.floor(scaled)),abs(mp.ceil(scaled)-scaled))
        numeric['minimum_distance_to_risk_grid_integer']=min(numeric['minimum_distance_to_risk_grid_integer'],gap)
        if gap<=mp.mpf('1e-60'):
            raise AuditUnresolved(('near_risk_grid_boundary',rec['run_id'],arm,n,key))
    reported=Counter(rec['support_branch_counts'])
    assert sum(reported.values())==3125
    if any(not mandatory[label]<=reported[label]<=possible[label] for label in set(reported)|set(possible)):
        raise AuditUnresolved(('interval_support_branch_count_requires_refinement',rec['run_id'],arm,n,
                              dict(mandatory),dict(possible),dict(reported)))
    assert rec['accepted_keys']==[i for i,value in enumerate(grid) if value<=0]
    return 3125


def check_evaluation(row,rec,arm,n,w,data):
    truth=data['truth']['worlds'][w];feasible=set(truth['feasible_keys'])
    selected=rec['recommended_keys'];objectives=data['objectives'];h0=F(truth['optimum_lower_exact'])
    unsafe=any(key not in feasible for key in selected);empty=not selected
    safe_hv=hv(objectives,[key for key in selected if key in feasible])
    assert row['unsafe']==unsafe and row['empty']==empty
    assert F(row['feasible_hypervolume_exact'])==safe_hv
    assert F(row['relative_hypervolume_exact'])==safe_hv/h0
    assert F(row['feasible_hypervolume_loss_exact'])==h0-safe_hv
    close(row['relative_hypervolume'],safe_hv/h0);close(row['feasible_hypervolume_loss'],h0-safe_hv)
    assert row['safe_quality_success']=={rho:not empty and not unsafe and safe_hv>=F(rho)*h0 for rho in RHOS}
    own=F(31707,160000) if arm==ARMS[0] else F(0)
    close(row['own_prior_relative_hypervolume'],own/h0)
    assert F(row['gain_from_own_prior_exact'])==safe_hv-own
    assert row['accepted_count']==len(rec['accepted_keys'])
    for field in ('support_branch_counts','empty_parameter_intersection','ambiguous_numeric_designs_abstained'):
        assert row[field]==rec[field]
    theta=F(truth['theta']);assert F(truth['variance'])==1
    coeffs=[float(mid(x)) for x in rec['coefficient_estimate_intervals']]
    design=data['designs'][arm][n]
    errors=[];excess=[]
    for key,phi in enumerate(data['_evaluation_features'][arm]):
        true=data['_evaluation_true_means'][w][key]
        prediction=fsum(x*y for x,y in zip(phi,coeffs))+data['_evaluation_offsets'][arm][key]
        errors.append(prediction-true)
        if rec['upper_risk_grid']:
            excess.append(float(F(rec['upper_risk_grid'][key],10**12))-true
                          -data['_evaluation_z_scale'][key])
    close(row['mean_surface_rmse_diagnostic'],sqrt(fsum(x*x for x in errors)/3125))
    close(row['mean_surface_max_abs_error_diagnostic'],max(map(abs,errors)))
    close(row['variance_estimate_error_diagnostic'],mid(rec['variance_estimate_interval'])-1)
    diagnostic=row['risk_upper_excess_diagnostic']
    if excess:
        close(diagnostic['minimum_excess'],min(excess));close(diagnostic['maximum_excess'],max(excess))
        close(diagnostic['mean_excess'],fsum(excess)/3125)
        assert diagnostic['undercoverage_count_diagnostic']==sum(x<0 for x in excess)
    else: assert diagnostic is None


def check_summary(summary,rows):
    index={(r['world_index'],r['arm'],r['budget'],r['seed']):r for r in rows}
    assert len(index)==1152
    cells={(x['world_index'],x['arm'],x['budget']):x for x in summary['cells']}
    assert len(cells)==len(summary['cells'])==18
    for (w,arm,n),cell in cells.items():
        selected=[index[w,arm,n,s] for s in range(64)]
        assert cell['replications']==64
        for field in ('unsafe','empty'): binomial_check(cell[field],sum(r[field] for r in selected))
        unsafe=cell['unsafe']['count'];upper=cell['unsafe']['ordinary_unadjusted_one_sided_95_upper']
        if unsafe==64: assert upper==1
        else: beta_check(upper,unsafe+1,64-unsafe,.95)
        for rho in RHOS: binomial_check(cell['success'][rho],sum(r['safe_quality_success'][rho] for r in selected))
        for field in ('relative_hypervolume','feasible_hypervolume_loss','accepted_count','own_prior_relative_hypervolume',
                      'mean_surface_rmse_diagnostic','mean_surface_max_abs_error_diagnostic','inference_seconds'):
            close(cell['mean_'+field],fsum(r[field] for r in selected)/64)
        counts=Counter()
        for r in selected: counts.update(r['support_branch_counts'])
        assert cell['support_branch_counts']==dict(counts)
        available=[r['risk_upper_excess_diagnostic'] for r in selected if r['risk_upper_excess_diagnostic'] is not None]
        assert cell['risk_grid_available_count']==len(available)
        if available: close(cell['mean_risk_upper_excess_on_available_grids'],fsum(r['mean_excess'] for r in available)/len(available))
        else: assert cell['mean_risk_upper_excess_on_available_grids'] is None
        assert cell['ambiguous_numeric_designs_abstained']==sum(r['ambiguous_numeric_designs_abstained'] for r in selected)
    seen=set()
    for row in summary['paired_knowledge_comparisons']:
        w,n,rho=row['world_index'],row['budget'],row['rho'];identity=(w,n,rho)
        assert identity not in seen;seen.add(identity)
        deltas=[int(index[w,ARMS[1],n,s]['safe_quality_success'][rho])-int(index[w,ARMS[0],n,s]['safe_quality_success'][rho]) for s in range(64)]
        assert row['unknown_only_success']==deltas.count(1) and row['known_only_success']==deltas.count(-1)
        assert row['same_outcome']==deltas.count(0)
        close(row['paired_difference_unknown_minus_known'],F(sum(deltas),64))
    assert seen=={(w,n,rho) for w in range(3) for n in BUDGETS for rho in RHOS}
    seen=set()
    for row in summary['paired_budget_comparisons']:
        w,arm,lo,hi,rho=(row[x] for x in ('world_index','arm','low_budget','high_budget','rho'))
        identity=(w,arm,lo,hi,rho);assert identity not in seen;seen.add(identity)
        deltas=[int(index[w,arm,hi,s]['safe_quality_success'][rho])-int(index[w,arm,lo,s]['safe_quality_success'][rho]) for s in range(64)]
        assert row['improved']==deltas.count(1) and row['worsened']==deltas.count(-1) and row['same']==deltas.count(0)
        close(row['paired_difference'],F(sum(deltas),64))
    assert seen=={(w,arm,lo,hi,rho) for w in range(3) for arm in ARMS for lo,hi in ((60,240),(240,960)) for rho in RHOS}


def full_audit(source,data):
    progress={'raw_response_records_read':0,'recommendations_fully_checked':0,'full_risk_grid_entries_checked':0}
    data['_audit_progress']=progress
    assert not (source/'failure.json').exists()
    ready=data['ready'];started=read(source/'started.json')
    assert started['ready_sha256']==sha(source/'ready.json') and started['new_simulator_calls']==0
    summary=read(source/'summary.json');rows=read(source/'results.json')
    assert summary['protocol_sha256']==sha(source/'protocol.json')
    assert summary['source_events_sha256']==sha(OLD/'events.jsonl')
    assert summary['analysis_events_sha256']==sha(source/'analysis_events.jsonl')
    assert summary['new_source_hashes']==ready['new_source_hashes'] and summary['method_budget_records']==len(rows)==1152
    assert summary['counts']['formal_response_records_read']==184320 and summary['counts']['runs_completed']==192
    assert summary['counts']['new_simulator_calls']==summary['counts']['new_independent_confirmation_samples']==0
    assert summary['prior_root_format_preview_records']==60
    numeric={'minimum_distance_to_risk_grid_integer':mp.inf,'prepared_mp':{},
             'alternative_conservative_grid_matches':0,'retained_outer_set_exact_emptiness_unresolved_records':0}
    data['_evaluation_features']={arm:[tuple(map(float,phi)) for phi in data['designs'][arm][60]['features']] for arm in ARMS}
    data['_evaluation_offsets']={arm:list(map(float,data['designs'][arm][60]['offsets'])) for arm in ARMS}
    data['_evaluation_true_means']={w:[float(value+F(truth['theta'])) for value in data['means']]
                                     for w,truth in enumerate(data['truth']['worlds'])}
    data['_evaluation_z_scale']=[float(F('1.2815515655445'))*float(s) for s in data['scales']]
    for arm in ARMS:
        for n in BUDGETS:
            design=data['designs'][arm][n]
            numeric['prepared_mp'][arm,n]=[(tuple(m(x) for x in phi),*(m(x) for x in geometry),m(offset),m(s))
                for phi,geometry,offset,s in zip(design['features'],design['geometry'],design['offsets'],data['scales'])]
    by_id={(r['run_id'],r['arm'],r['budget']):r for r in rows};assert len(by_id)==1152
    all_row_order=[];event_count=Counter();raw_count=grids=rec_count=portfolios=0
    optimum_cache={};new_event_index=0;inference_times=[]
    journal=(source/'analysis_events.jsonl').open(encoding='utf-8')
    def next_event():
        nonlocal new_event_index
        line=next(journal);new_event_index+=1;value=json.loads(line);event_count[value['event']]+=1;return value
    for path in historical_paths(data['protocol']['order']):
        run_id,w,seed=path['run_id'],path['world_index'],path['seed']
        event=next_event();assert event['event']=='source_path_loaded'
        assert (event['run_id'],event['world_index'],event['seed'])==(run_id,w,seed)
        assert event['response_count']==960
        assert event['source_first_line']==path['source_first_line'] and event['source_last_line']==path['source_last_line']
        raw_count+=len(path['responses']);progress['raw_response_records_read']=raw_count
        states=exact_statistics(path['responses'],data)
        evaluation=read(source/'evaluations'/f'{run_id}.json');assert len(evaluation)==6
        ordered=[]
        for n in BUDGETS:
            for arm in ARMS:
                event=next_event();assert event['event']=='recommendation_saved'
                assert (event['run_id'],event['world_index'],event['seed'],event['budget'],event['arm'])==(run_id,w,seed,n,arm)
                expected=source/'recommendations'/f'{run_id}_n{n}_{arm}.json'
                assert source/event['path']==expected and sha(expected)==event['sha256']
                rec=read(expected);row=by_id[run_id,arm,n]
                assert (rec['run_id'],rec['world_index'],rec['seed'],rec['arm'])==(run_id,w,seed,arm)
                assert row['recommendation_path']==event['path'] and row['recommendation_sha256']==event['sha256']
                assert rec['inference_seconds']==row['inference_seconds']>=0
                inference_times.append(row['inference_seconds'])
                grids+=check_recommendation(rec,arm,n,states[arm,n],data,numeric)
                accepted=tuple(rec['accepted_keys'])
                if accepted not in optimum_cache:
                    answer=optimum(data['objectives'],accepted);optimum_cache[accepted]=answer;portfolios+=answer[3]
                value,keys,_,_=optimum_cache[accepted]
                assert F(rec['hypervolume_exact'])==value and tuple(rec['recommended_keys'])==keys
                check_evaluation(row,rec,arm,n,w,data)
                ordered.append(row);all_row_order.append(row);rec_count+=1
                progress.update(recommendations_fully_checked=rec_count,full_risk_grid_entries_checked=grids)
        assert evaluation==ordered
        event=next_event();assert event['event']=='run_evaluated' and event['recommendations']==6
        assert (event['run_id'],event['world_index'],event['seed'])==(run_id,w,seed)
        if rec_count%96==0: print(f'Independently checked {rec_count}/1152 recommendations; risk grids={grids}',flush=True)
    assert not journal.readline();journal.close()
    assert rows==all_row_order and raw_count==184320 and rec_count==1152
    assert event_count==Counter({'source_path_loaded':192,'recommendation_saved':1152,'run_evaluated':192})
    close(summary['counts']['inference_seconds'],fsum(inference_times))
    check_summary(summary,rows)
    # Verify input/output stability across the full read-only audit.
    for name,value in ready['input_hashes'].items(): assert sha(source/name)==value
    for name,value in ready['old_source_hashes'].items(): assert sha(OLD/name)==value
    return {'status':'passed','results_sha256':sha(source/'results.json'),'summary_sha256':sha(source/'summary.json'),
        'analysis_events_sha256':sha(source/'analysis_events.jsonl'),'source_events_sha256':sha(OLD/'events.jsonl'),
        'raw_response_records_read':raw_count,'distinct_raw_response_identities_checked':raw_count,
        'original_source_events_checked':7488,'analysis_events_checked':new_event_index,
        'independent_paths_checked':192,'recommendations_checked':rec_count,
        'exact_WLS_coefficient_and_SSE_states_checked':rec_count,'full_risk_grid_entries_checked':grids,
        'empty_parameter_intersection_records_without_grids':sum(r['empty_parameter_intersection'] for r in rows),
        'different_accepted_sets_exhaustively_optimized':len(optimum_cache),
        'integer_frontier_portfolios_enumerated':portfolios,'evaluation_records_checked':1152,
        'condition_cells_checked':18,'quality_count_cells_checked':72,'knowledge_pairs_checked':36,'budget_pairs_checked':48,
        'ordinary_two_sided_binomial_reference_intervals_checked':108,'ordinary_one_sided_reference_uppers_checked':18,
        'independent_beta_CDF_values_checked':beta_check.cache_info().currsize,
        'minimum_high_precision_distance_to_risk_grid_integer':mp.nstr(numeric['minimum_distance_to_risk_grid_integer'],40),
        'alternative_conservative_grid_matches':numeric['alternative_conservative_grid_matches'],
        'retained_outer_set_exact_emptiness_unresolved_records':numeric['retained_outer_set_exact_emptiness_unresolved_records'],
        'sampler_calls':0,'new_random_responses':0,'algorithm_replays_using_production_functions':0,
        'exact_scope':'source identities/hashes; all public matrices; all saved-response WLS coefficients/SSE; accepted sets from integer grids; portfolio hypervolume and selected keys; safety/quality booleans/counts/pairing',
        'high_precision_scope':'all available full-domain risk integers compared with exact-slab or declared-valid prior-Cauchy outer expressions independently at 90 digits; expression distance from every integer boundary checked >1e-60; conservative ceil disagreement or unresolved branch assignment returns audit_unresolved, not producer error; primitive calibration CDF at 180 digits; descriptive floating metrics and beta endpoints; comparisons are not independent outward proofs',
        'selection_scope':'same-data development counts; ordinary binomial intervals are not postselection-adjusted or independent confirmation'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/regression_information_ablation')
    parser.add_argument('--mode',choices=('prepared','full'),required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    started=time.monotonic();result,data=preparation(args.source)
    if args.mode=='full':
        try:
            result.update(full_audit(args.source,data))
        except AuditUnresolved as error:
            result.update(status='audit_unresolved',reason=repr(error),
                          scope='Independent audit needs refinement; no assertion that the production rule is invalid',
                          **data.get('_audit_progress',{}))
    result.update(checked_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  elapsed_seconds=time.monotonic()-started,audit_source_sha256=sha(Path(__file__)),
                  production_modules_imported=[],audit_mode=args.mode)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('status','audit_mode','elapsed_seconds','raw_response_records_read','sampler_calls')},ensure_ascii=False))


if __name__=='__main__': main()
