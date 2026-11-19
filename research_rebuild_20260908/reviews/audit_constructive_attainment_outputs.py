"""Independent read-only audit of all declared constructive attainment results."""
from fractions import Fraction as F
from pathlib import Path
import argparse
import hashlib
import heapq
import json
import sys
import time
import mpmath as mp

from attainment_audit_helpers import (M, Phi, inside, public_model, all_portfolios,
    check_geometry, independent_coefficients, check_leaf, integrate_reference)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/constructive_attainment_diagnostic'
DEST = ROOT/'reviews/constructive_attainment_output_independent_audit.json'
WORLDS = [(F(-1,20),F(3,5)), (F(-1,20),F(7,5)), (F(1,5),F(3,5)), (F(1,5),F(7,5))]
RHOS = (F(1,2),F(4,5),F(9,10),F(1))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def completed_records():
    """Audit only records whose post-write event is already persistent.

    This permits useful independent checks while the bounded analytical study
    is still producing other cases. Final assertions still require all 60.
    """
    seen = set()
    deadline = time.monotonic()+7200
    while True:
        text = (OUT/'execution_events.jsonl').read_text(encoding='utf-8')
        lines = text.splitlines()
        if text and not text.endswith('\n'):
            lines = lines[:-1]
        events = [json.loads(line) for line in lines]
        for event in events:
            if event['event'] != 'integral_saved' or event['integral_id'] in seen:
                continue
            path = OUT/event['path']
            assert hashlib.sha256(path.read_bytes()).hexdigest() == event['sha256']
            seen.add(event['integral_id'])
            yield path
        if any(event['event']=='all_results_saved' for event in events):
            return
        if time.monotonic()>deadline:
            raise TimeoutError('Analytical output did not complete; no final audit claim is produced')
        time.sleep(2)


def shape(curve):
    return (curve['attainable'], F(curve['z_plus']), tuple(map(F,curve['r_bounds'])),
            tuple((F(s['left']),F(s['right']),F(s['intercept']),F(s['slope'])) for s in curve['segments']))


def check_constants(constants):
    checked = 0
    for degree in (11,23,31):
        row = constants[str(degree)]
        t,c,z = [F(row[key]) for key in ('student_upper_critical','chi_square_lower_critical','z_plus')]
        assert z == F(1281551565545,10**12)
        assert row['degrees_of_freedom'] == degree and row['sample_size'] == degree+1
        assert row['one_sided_error_allocation'] == '1/40'
        assert row['fixed_look_joint_error_bound'] == '1/20'
        assert F(row['student_cdf_interval'][0]) >= F(39,40)
        assert F(row['chi_square_cdf_interval'][1]) <= F(1,40)
        assert F(row['z_plus_cdf_interval'][0]) >= F(9,10)
        mt,mc = M(t),M(c)
        student = 1-mp.betainc(mp.mpf(degree)/2,mp.mpf('0.5'),0,degree/(degree+mt*mt),regularized=True)/2
        chi = mp.gammainc(mp.mpf(degree)/2,0,mc/2)/mp.gamma(mp.mpf(degree)/2)
        inside(student,row['student_cdf_interval'])
        inside(chi,row['chi_square_cdf_interval'])
        inside(Phi(M(z)),row['z_plus_cdf_interval'])
        checked += 3
    return checked


def check_segments(record,curve,constants):
    theta,variance = map(F,record['source_parameter'])
    precision = F(record['precision'])
    degrees = record['budget']-1
    t,c = [F(constants[str(degrees)][key]) for key in ('student_upper_critical','chi_square_lower_critical')]
    result = record['integration']
    cutoff = F(result['tail_cutoff'])
    assert cutoff == 256
    cap = F(8,5)*c/variance
    cuts = {c,cutoff}
    if c < cap < cutoff:
        cuts.add(cap)
    for line in curve['segments']:
        lo,hi,i,s = map(F,(line['left'],line['right'],line['intercept'],line['slope']))
        points = [lo,hi]
        for level in (theta,F(3,10)):
            root = (level-i)/s
            if root >= 0 and lo <= root <= hi:
                points.append(root)
        for root in points:
            q = c*root*root/variance
            if c < q < min(cap,cutoff):
                cuts.add(q)
    expected = list(zip(sorted(cuts),sorted(cuts)[1:]))
    segments = result['initial_segments']
    assert [(F(s['left']),F(s['right'])) for s in segments] == expected
    coefficients = []
    for segment,(left,right) in zip(segments,expected):
        mid = (left+right)/2
        a = min(F(8,5),variance*mid/c)
        chosen = next(line for line in curve['segments'] if F(line['left'])**2 <= a <= F(line['right'])**2)
        assert segment['active_line'] == {key:chosen[key] for key in ('intercept','slope','design_key')}
        boundary = M(chosen['intercept'])+M(chosen['slope'])*mp.sqrt(M(a))
        branch = 'unbounded_location' if boundary >= M(F(3,10)) else ('zero_success' if boundary < M(theta) else 'finite_location')
        assert segment['branch'] == branch
        assert segment['variance_capped'] == (mid >= cap)
        A,B,D = independent_coefficients(segment,theta,variance,precision,t,c,degrees)
        for value,key in ((A,'A_interval'),(B,'B_interval'),(D,'D_interval')):
            inside(value,segment[key])
        coefficients.append((A,B,D))
    return coefficients


def check_trace(integration):
    active,heap,serial = {},[],0
    for cell in integration['initial_cell_intervals']:
        key = (F(cell['left']),F(cell['right']))
        pair = tuple(map(F,cell['integral_interval']))
        assert key not in active and 0 <= pair[0] <= pair[1]
        active[key] = pair
        heapq.heappush(heap,(-(pair[1]-pair[0]),key[0],serial,key));serial+=1
    assert sorted(active) == [(F(s['left']),F(s['right'])) for s in integration['initial_segments']]
    for iteration,step in enumerate(integration['split_trace'],1):
        negwidth,left,_,key = heapq.heappop(heap)
        assert step['split'] == iteration
        assert key == (F(step['parent_left']),F(step['parent_right']))
        pair = active.pop(key)
        assert F(step['parent_uncertainty']) == pair[1]-pair[0] == -negwidth > 0
        mid = (key[0]+key[1])/2
        assert [(F(c['left']),F(c['right'])) for c in step['children']] == [(key[0],mid),(mid,key[1])]
        for child in step['children']:
            ck = F(child['left']),F(child['right'])
            cp = tuple(map(F,child['integral_interval']))
            assert ck not in active and 0 <= cp[0] <= cp[1]
            active[ck] = cp
            heapq.heappush(heap,(-(cp[1]-cp[0]),ck[0],serial,ck));serial+=1
    final = {(F(c['left']),F(c['right'])):tuple(map(F,c['integral_interval'])) for c in integration['final_leaves']}
    assert active == final
    assert len(active) == integration['leaves'] <= integration['max_leaves'] == 4096
    assert len(integration['split_trace']) == integration['splits']
    assert len(integration['initial_segments'])+integration['splits'] == integration['leaves']


def audit():
    if not OUT.is_dir():
        raise FileNotFoundError('The analytical source directory must already exist')
    if DEST.resolve().is_relative_to(OUT.resolve()):
        raise ValueError('The audit record must be outside the read-only analytical source directory')
    if DEST.exists():
        raise FileExistsError('An existing audit record cannot be replaced; choose a new --output path')
    start = time.perf_counter()
    constants = read(OUT/'constants.json')
    distributions = check_constants(constants)
    geometry_file = read(OUT/'geometry.json')
    geometry_stats = check_geometry(geometry_file['geometry'])
    curves = {row['curve_id']:row['curve'] for row in geometry_file['named_curves']}
    assert len(curves) == len(geometry_file['named_curves'])
    means,scales,objectives = public_model()
    portfolios = all_portfolios(objectives)
    order = sorted(range(32),key=lambda k:(scales[k]**2,k))
    optima = []
    for theta,variance in WORLDS:
        feasible = {key for key in range(32) if Phi((-M(means[key])-M(theta))/(M(scales[key])*mp.sqrt(M(variance)))) >= M(F(9,10))}
        optima.append(max(hv for keys,hv in portfolios if set(keys) <= feasible))
    # These upper bounds were independently audited in the preceding study.
    prior = ROOT/'outputs/gaussian_information_capacity_diagnostic'
    common = {(r['world'],r['budget']):F(r['inversion']['success_probability_upper_exact'])
              for r in read(prior/'common_bad_world_bounds.json')}
    quality = {(r['world'],r['budget'],F(r['rho'])):F(r['inversion']['success_probability_upper_exact'])
               for r in read(prior/'quality_success_bounds.json')}
    records,reference = {},{}
    total_leaves=total_splits=0
    for path in completed_records():
        record = read(path)
        identity = record['integral_id']
        assert identity not in records
        records[identity] = record
        world,budget = record['world'],record['budget']
        assert tuple(map(F,record['source_parameter'])) == WORLDS[world]
        assert budget in (12,24,32)
        assert F(record['precision']) == sum((1/scales[k]**2 for k in order[:budget]),F(0))
        curve = curves[record['curve_id']]
        result = record['integration']
        coefficients = check_segments(record,curve,constants)
        check_trace(result)
        previous = None
        for leaf in result['final_leaves']:
            if previous is not None:
                assert F(previous['right']) == F(leaf['left'])
            index = leaf['segment_index']
            check_leaf(leaf,result['initial_segments'][index],coefficients[index],budget-1)
            previous = leaf
        lower = sum((F(l['integral_interval'][0]) for l in result['final_leaves']),F(0))
        upper = sum((F(l['integral_interval'][1]) for l in result['final_leaves']),F(0))+F(result['tail_success_interval'][1])
        assert result['tail_success_interval'][0] == '0'
        assert F(result['tail_success_interval'][1]) == F(result['raw_tail_probability_interval'][1])
        tail = mp.gammainc(mp.mpf(budget-1)/2,128,mp.inf)/mp.gamma(mp.mpf(budget-1)/2)
        inside(tail,result['raw_tail_probability_interval'])
        assert tuple(map(F,result['integral_interval'])) == (lower,min(F(1),upper))
        assert F(result['actual_safe_success_probability_lower_exact']) == lower
        assert F(result['integral_width_exact']) == upper-lower
        assert F(result['tolerance_exact']) == F(1,10**6)
        assert result['converged'] == (upper-lower <= F(1,10**6))
        assert result['integral_upper_is_not_actual_success_upper'] is True
        assert result['new_simulation_calls'] == 0
        numeric = integrate_reference(result['initial_segments'],coefficients,budget-1)
        inside(numeric,result['integral_interval'])
        reference[identity] = mp.nstr(numeric,40)
        total_leaves+=result['leaves'];total_splits+=result['splits']
        print(json.dumps({'checked_integral':identity,'leaves':result['leaves'],'finite_integral_reference':mp.nstr(numeric,15)}),flush=True)
    results = read(OUT/'results.json')
    seen=set()
    for row in results:
        world,budget,kind = row['world'],row['budget'],row['kind']
        assert tuple(map(F,row['source_parameter'])) == WORLDS[world]
        assert F(row['h0_upper_exact']) == optima[world]
        rho = None if row['rho'] is None else F(row['rho'])
        key = world,budget,kind,rho
        assert key not in seen
        seen.add(key)
        record = records[row['integral_id']]
        assert record['world'] == world and record['budget'] == budget
        assert shape(curves[row['curve_id']]) == shape(curves[record['curve_id']])
        result = record['integration']
        lower = F(result['actual_safe_success_probability_lower_exact'])
        if kind == 'quality':
            assert rho in RHOS
            assert F(row['geometric_threshold_exact']) == rho*optima[world]
            assert F(curves[row['curve_id']]['threshold']) == rho*optima[world]
            info = quality[world,budget,rho]
        else:
            assert kind == 'nonempty' and rho is None and row['geometric_threshold_exact'] is None
            assert curves[row['curve_id']]['kind'] == 'nonempty'
            info = common[world,budget]
        assert tuple(map(F,row['coverage_event_probability_interval'])) == tuple(map(F,result['integral_interval']))
        assert F(row['safe_event_success_lower']) == lower <= info == F(row['information_success_upper'])
        assert F(row['attainability_gap']) == info-lower
        assert row['converged'] == result['converged'] and row['leaves'] == result['leaves']
    expected = {(w,n,'quality',r) for w in range(4) for n in (12,24,32) for r in RHOS}
    expected |= {(w,n,'nonempty',None) for w in range(4) for n in (12,24,32)}
    assert seen == expected and len(results) == 60
    report = {'status':'passed','result_rows':60,'quality_rows':48,'nonempty_rows':12,
              'unique_integrals':len(records),'final_leaves_checked':total_leaves,'priority_splits_replayed':total_splits,
              'distribution_comparisons':distributions,'geometry':geometry_stats,
              'independent_finite_integral_references':reference,
              'independent_distribution_digits':100,'independent_quadrature_digits':50,
              'production_mathematics_imported':False,'new_simulation_calls':0,
              'elapsed_seconds':time.perf_counter()-start,
              'scope':'Exact geometry and structural replay; exact rational final enclosure arithmetic; high-precision special-function and smooth-integral diagnostics. Analytic proofs establish interval directions.'}
    report['source_directory']=str(OUT.resolve())
    report['observed_results_sha256']=hashlib.sha256((OUT/'results.json').read_bytes()).hexdigest()
    report['elapsed_seconds_includes_waiting_for_saved_inputs']=True
    report['audit_source_hashes']={path.name:hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (Path(__file__),Path(__file__).with_name('attainment_audit_helpers.py'))}
    DEST.parent.mkdir(parents=True,exist_ok=True)
    with DEST.open('x',encoding='utf-8') as handle:
        handle.write(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Independently audit the complete fixed constructive-attainment output; never overwrite source or audit records.')
    parser.add_argument('legacy_source',nargs='?',type=Path,help=argparse.SUPPRESS)
    parser.add_argument('--source',type=Path,help='Analytical output directory (default: original declared study).')
    parser.add_argument('--output',type=Path,default=DEST,help='New audit JSON path outside the analytical source directory; existing paths are rejected.')
    args=parser.parse_args()
    if args.source is not None and args.legacy_source is not None:
        parser.error('Provide the source by --source or the legacy positional argument, not both')
    OUT=(args.source or args.legacy_source or OUT).resolve()
    DEST=args.output.resolve()
    audit()
