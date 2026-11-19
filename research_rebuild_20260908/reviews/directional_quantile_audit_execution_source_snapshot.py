"""Independent exact geometry and numerical checks; no observations or RNG.

The public test model has nine controls and rank one or two.  Formal output
adaptation is added only after its producer schema is fixed.  This module does
not import the production numerical, inference, or distribution routines.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import heapq
from itertools import combinations
import json
from math import isqrt
from pathlib import Path
import time

import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
Z = F(1281551565545, 10**12)
REFERENCE_RADIUS = 8
REFERENCE_PRECISION = 50
REFERENCE_ORDERS = (32, 48)
REFERENCE_BUDGET_SECONDS = 180


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def m(value):
    q = F(value)
    return mp.mpf(q.numerator) / q.denominator


def inverse(matrix):
    n = len(matrix)
    a = [[F(v) for v in row] + [F(i == j) for j in range(n)]
         for i, row in enumerate(matrix)]
    for col in range(n):
        row = next(i for i in range(col, n) if a[i][col])
        a[col], a[row] = a[row], a[col]
        pivot = a[col][col]
        a[col] = [v / pivot for v in a[col]]
        for i in range(n):
            if i != col:
                v = a[i][col]
                a[i] = [x - v*y for x, y in zip(a[i], a[col])]
    return [row[n:] for row in a]


def quadratic(vector, matrix):
    return sum((vector[i]*matrix[i][j]*vector[j]
                for i in range(len(vector)) for j in range(len(vector))), F(0))


def public_geometry(rank):
    if type(rank) is not int or rank not in (1, 2):
        raise ValueError('Only the two public numerical models are supported')
    t = [F(i, 4) for i in range(-4, 5)]
    features = [[F(1)] + ([x] if rank == 2 else []) for x in t]
    scales = [F(1, 2) + x*x/4 for x in t]
    matrix = [[sum((f[i]*f[j]/(s*s) for f, s in zip(features, scales)), F(0))
               for j in range(rank)] for i in range(rank)]
    covariance = inverse(matrix)
    h = [quadratic(f, covariance) for f in features]
    return {'rank': rank, 'budget': 9, 'degrees': 9-rank, 't': t,
            'features': features, 'scales': scales, 'M': matrix, 'C': covariance,
            'h': h}


def sqrt_bounds(value, digits=100):
    value = F(value)
    if value < 0:
        raise ValueError('Negative radicand')
    scale = 10**digits
    a = isqrt(value.numerator * scale*scale // value.denominator)
    lower = F(a, scale)
    upper = lower if lower*lower == value else F(a+1, scale)
    assert lower*lower <= value <= upper*upper
    return lower, upper


def normal_cdf(x):
    return mp.erfc(-x/mp.sqrt(2))/2


def chi_square_survival(x, degrees):
    if x <= 0:
        return mp.mpf(1)
    return mp.gammainc(mp.mpf(degrees)/2, x/2, mp.inf, regularized=True)


def numeric_directions(geometry):
    rank = geometry['rank']
    C = geometry['C']
    # The declared symmetric model has an exactly diagonal covariance.
    assert all(C[i][j] == 0 for i in range(rank) for j in range(rank) if i != j)
    out = []
    for phi, s, h in zip(geometry['features'], geometry['scales'], geometry['h']):
        a = mp.sqrt(m(h))
        d = [m(phi[j])*mp.sqrt(m(C[j][j]))/a for j in range(rank)]
        k = m(Z*s)/a
        assert abs(sum(v*v for v in d)-1) < mp.mpf('1e-45')
        out.append((d, k))
    return out


def envelope_range(geometry, critical, box):
    """High precision actual affine range on a box, not a second outward proof."""
    c = m(critical)
    lows, highs = [mp.mpf(0)], [mp.mpf(0)]
    for d, k in numeric_directions(geometry):
        lo = hi = k
        for a, pair in zip(d, box):
            x, y = (m(v) for v in pair)
            lo += min(-a*x, -a*y)
            hi += max(-a*x, -a*y)
        lows.append(lo/(c+k))
        highs.append(hi/(c+k))
    # max individual minima is a valid lower bound for the max on the box.
    return max(lows), max(highs)


def interval_pair(record):
    if isinstance(record, (list, tuple)):
        assert len(record) == 2
        out = tuple(F(v) for v in record)
    elif isinstance(record, dict):
        out = F(record['lo']), F(record['hi'])
    else:
        raise TypeError('Unknown interval representation')
    assert out[0] <= out[1]
    return out


def contains_numeric(interval, x, tolerance='1e-65'):
    lo, hi = interval_pair(interval)
    eps = mp.mpf(tolerance)
    assert m(lo)-eps <= x <= m(hi)+eps, (str(x), str(lo), str(hi))


def exact_interval_sum(intervals):
    pairs = [interval_pair(v) for v in intervals]
    return (sum((a for a, b in pairs), F(0)), sum((b for a, b in pairs), F(0)))


def normal_box_mass(box):
    return mp.fprod(normal_cdf(m(b))-normal_cdf(m(a)) for a, b in box)


class ReferenceBudgetExhausted(RuntimeError):
    pass


def _reference_guard(deadline):
    if time.monotonic() >= deadline:
        raise ReferenceBudgetExhausted('The fixed shared reference budget was exhausted')


def _unique_cuts(values, lower, upper):
    values = sorted([lower, upper] + [x for x in values if lower < x < upper])
    out = []
    for x in values:
        if not out or abs(x-out[-1]) > mp.mpf('1e-40'):
            out.append(x)
    return out


def _reference_lines(geometry, critical):
    c = m(critical)
    directions = numeric_directions(geometry)
    # On Z1 >= 0 the member with nonpositive t maximizes the paired slope.
    # All +/-t pairs have exactly the same first direction and k.
    indices = range(9) if geometry['rank'] == 1 else range(4, 9)
    lines = [(mp.mpf(0), mp.mpf(0), mp.mpf(0))]
    for i in indices:
        d, k = directions[i]
        lines.append((-d[0]/(c+k), abs(d[1])/(c+k) if len(d) == 2 else mp.mpf(0), k/(c+k)))
    return lines


def _outer_cuts(lines, radius):
    """Topology changes of pairwise crossings, before any integration values."""
    points = []
    for i, j in combinations(range(len(lines)), 2):
        a, b, d = (lines[i][k]-lines[j][k] for k in range(3))
        if b:
            for x in (-radius, radius):
                points.append(-(a*x+d)/b)
        if a == 0 and b:
            points.append(-d/b)
    for i, j, k in combinations(range(len(lines)), 3):
        a1,b1,d1 = (lines[i][u]-lines[j][u] for u in range(3))
        a2,b2,d2 = (lines[i][u]-lines[k][u] for u in range(3))
        determinant = a1*b2-a2*b1
        if abs(determinant) > mp.mpf('1e-45'):
            points.append((a2*d1-a1*d2)/determinant)
    return _unique_cuts(points, mp.mpf(0), radius)


def _inner_cuts(lines, y, radius):
    points = []
    for i,j in combinations(range(len(lines)),2):
        a = lines[i][0]-lines[j][0]
        if abs(a) > mp.mpf('1e-45'):
            points.append(-((lines[i][1]-lines[j][1])*y+lines[i][2]-lines[j][2])/a)
    return _unique_cuts(points,-radius,radius)


def _sf_reference_fast(x, df):
    """Independent closed finite recurrence for the two declared residual df."""
    if x <= 0:
        return mp.mpf(1)
    u=x/2
    if df == 8:
        return mp.exp(-u)*(1+u+u*u/2+u*u*u/6)
    assert df == 7
    return mp.erfc(mp.sqrt(u))+mp.exp(-u)*mp.sqrt(u/mp.pi)*(2+4*u/3+8*u*u/15)


def _gauss_integral(function, left, right, rule, deadline):
    _reference_guard(deadline)
    half=(right-left)/2
    mid=(right+left)/2
    values=[]
    for x,w in rule:
        _reference_guard(deadline)
        values.append(w*function(mid+half*x))
    return half*mp.fsum(values)


def high_precision_reference(geometry, critical, rule, deadline):
    """Fixed-box GL reference only: quadrature-order difference is not an error bound."""
    radius=mp.mpf(REFERENCE_RADIUS)
    rank=geometry['rank']
    lines=_reference_lines(geometry,critical)
    denominator=mp.sqrt(2*mp.pi)
    normal_density=lambda x: mp.exp(-x*x/2)/denominator
    inner_segments=0
    def inner(y):
        nonlocal inner_segments
        cuts=_inner_cuts(lines,y,radius)
        pieces=[]
        for left,right in zip(cuts,cuts[1:]):
            mid=(left+right)/2
            # Pairwise cuts guarantee this same affine member attains the max
            # throughout the open segment.  This is a numerical reference choice.
            a,b,d=max(lines,key=lambda line:line[0]*mid+line[1]*y+line[2])
            inner_segments+=1
            def integrand(x):
                rr=max(mp.mpf(0),a*x+b*y+d)
                return normal_density(x)*_sf_reference_fast(geometry['degrees']*rr*rr,geometry['degrees'])
            pieces.append(_gauss_integral(integrand,left,right,rule,deadline))
        return mp.fsum(pieces)
    if rank == 1:
        value=inner(mp.mpf(0))
        outer_segments=0
    else:
        cuts=_outer_cuts(lines,radius)
        outer_segments=len(cuts)-1
        value=2*mp.fsum(_gauss_integral(lambda y:normal_density(y)*inner(y),a,b,rule,deadline)
                       for a,b in zip(cuts,cuts[1:]))
    return value,{'outer_segments':outer_segments,'inner_segments_evaluated':inner_segments}


def run_references(geometries_and_criticals):
    """All ten predeclared conditions retained, sharing one fixed 180 s budget."""
    started=time.monotonic()
    deadline=started+REFERENCE_BUDGET_SECONDS
    results=[]
    with mp.workdps(REFERENCE_PRECISION):
        rules={}
        exhausted=False
        for order in REFERENCE_ORDERS:
            try:
                _reference_guard(deadline)
                nodes,weights=mp.gauss_quadrature(order,'legendre')
                _reference_guard(deadline)
            except ReferenceBudgetExhausted:
                exhausted=True
                break
            rules[order]=list(zip(nodes,weights))
        for geometry,criticals in geometries_and_criticals:
            for c in criticals:
                rec={'rank':geometry['rank'],'critical_exact':str(c),'estimates':[],
                     'status':'not_completed','precision_digits':REFERENCE_PRECISION,
                     'reference_box_radius':REFERENCE_RADIUS}
                for order in REFERENCE_ORDERS:
                    if exhausted:
                        break
                    try:
                        value,counts=high_precision_reference(geometry,c,rules[order],deadline)
                    except ReferenceBudgetExhausted:
                        exhausted=True
                        break
                    rec['estimates'].append({'order':order,'value':mp.nstr(value,45),**counts})
                if len(rec['estimates'])==2:
                    rec['status']='both_fixed_orders_completed'
                    rec['absolute_order_difference']=mp.nstr(abs(mp.mpf(rec['estimates'][1]['value'])-mp.mpf(rec['estimates'][0]['value'])),40)
                rec['outside_box_probability_reference']=mp.nstr(1-(normal_cdf(mp.mpf(8))-normal_cdf(mp.mpf(-8)))**geometry['rank'],45)
                rec['quadrature_difference_scope']='Convergence diagnostic only; not a rigorous integration error bound.'
                results.append(rec)
    return {'status':'budget_exhausted' if exhausted else 'all_fixed_orders_completed',
            'rows':results,'elapsed_seconds':time.monotonic()-started,
            'shared_budget_seconds':REFERENCE_BUDGET_SECONDS,'new_scalar_responses':0,
            'rigorous_probability_enclosure':False}


def check_geometry(saved, rank):
    geometry=public_geometry(rank)
    assert saved['rank']==rank and saved['degrees']==9-rank
    data=saved['metadata']
    assert data['construction']=='nine_point_public_geometry' and data['sample_size']==9
    assert [F(v) for v in data['points_exact']]==geometry['t']
    assert [F(v) for v in data['scales_exact']]==geometry['scales']
    for field,key in [('features_exact','features'),('information_matrix_exact','M'),('covariance_matrix_exact','C')]:
        assert [[F(v) for v in row] for row in data[field]]==geometry[key]
    assert [F(v) for v in data['h_exact']]==geometry['h']
    assert data['normalization_identity_exact']==['1']*9 and F(data['z_plus_exact'])==Z
    assert data['precision_decimal_digits']==80
    contains_numeric(data['z_plus_cdf_interval'],normal_cdf(m(Z)))
    assert interval_pair(data['z_plus_cdf_interval'])[0]>=F(9,10)
    for h,box,(direction,k),saved_direction,saved_k in zip(geometry['h'],data['a_intervals'],numeric_directions(geometry),saved['directions'],saved['k_intervals']):
        lo,hi=interval_pair(box)
        assert 0<lo and lo*lo<=h<=hi*hi
        for value,enclosure in zip(direction,saved_direction):
            contains_numeric(enclosure,value)
        contains_numeric(saved_k,k)
    return geometry


def check_quantile(record,degrees,target):
    assert record['degrees']==degrees and F(record['target_exact'])==target
    initial=record['initial_bracket']
    left,right=F(initial['lower_exact']),F(initial['upper_exact'])
    assert (left,right)==(F(0),F(64))
    for point,key in ((left,'lower_cdf_interval'),(right,'upper_cdf_interval')):
        contains_numeric(initial[key],1-chi_square_survival(m(point),degrees))
    assert interval_pair(initial['lower_cdf_interval'])[1]<=target
    assert interval_pair(initial['upper_cdf_interval'])[0]>=target
    for item in record['trace']:
        midpoint=(left+right)/2
        assert F(item['midpoint_exact'])==midpoint and right-left>F(1,10**12)
        contains_numeric(item['cdf_interval'],1-chi_square_survival(m(midpoint),degrees))
        lo,hi=interval_pair(item['cdf_interval'])
        if item['action']=='move_lower':
            assert hi<=target
            left=midpoint
        else:
            assert item['action']=='move_upper' and lo>=target and hi>target
            right=midpoint
        assert (F(item['lower_after_exact']),F(item['upper_after_exact']))==(left,right)
    assert (F(record['lower_exact']),F(record['upper_exact']))==(left,right)
    assert F(record['width_exact'])==right-left<=F(1,10**12)
    assert record['cdf_requests']==len(record['trace'])+2
    for point,key in ((left,'lower_cdf_interval'),(right,'upper_cdf_interval')):
        contains_numeric(record[key],1-chi_square_survival(m(point),degrees))
    assert interval_pair(record['lower_cdf_interval'])[1]<=target<=interval_pair(record['upper_cdf_interval'])[0]
    return len(record['trace'])+4


def check_baseline(record,geometry):
    calls=check_quantile(record['norm_squared_quantile'],geometry['rank'],F(39,40))
    calls+=check_quantile(record['residual_lower_quantile'],geometry['degrees'],F(1,40))
    radius=mp.sqrt(m(record['norm_squared_quantile']['upper_exact']))
    scale=min(mp.mpf(1),mp.sqrt(m(record['residual_lower_quantile']['lower_exact'])/geometry['degrees']))
    k=max(value[1] for value in numeric_directions(geometry))
    contains_numeric(record['radius_interval'],radius)
    contains_numeric(record['residual_scale_lower_interval'],scale)
    contains_numeric(record['k_max_interval'],k)
    contains_numeric(record['c0_interval'],radius/scale+k*(1/scale-1))
    radius_lo,radius_hi=interval_pair(record['radius_interval'])
    scale_lo,scale_hi=interval_pair(record['residual_scale_lower_interval'])
    k_lo,k_hi=interval_pair(record['k_max_interval'])
    raw_lo,raw_hi=interval_pair(record['c0_interval'])
    assert 0<scale_lo<=scale_hi<=1
    norm_q=F(record['norm_squared_quantile']['upper_exact'])
    residual_q=F(record['residual_lower_quantile']['lower_exact'])/geometry['degrees']
    assert 0<radius_lo and radius_lo*radius_lo<=norm_q<=radius_hi*radius_hi
    if residual_q>=1:
        assert scale_lo==scale_hi==1
    else:
        assert scale_lo*scale_lo<=residual_q<=scale_hi*scale_hi
    # Exact endpoint algebra also validates the conservative r/r0/k corner,
    # not just the actual square-root expression evaluated at high precision.
    assert raw_hi>=radius_hi/scale_lo+k_hi*(1/scale_lo-1)
    assert raw_lo<=radius_lo/scale_hi+k_lo*(1/scale_hi-1)
    quantum=F(record['c0_quantum_exact'])
    assert quantum==F(1,10**12)
    upper=interval_pair(record['c0_interval'])[1]/quantum
    expected=F(-(-upper.numerator//upper.denominator))*quantum
    assert F(record['c0_exact'])==expected
    criticals=[F(v) for v in record['critical_values_exact']]
    assert criticals==[F(0),F(2),F(4),F(8),expected]
    assert F(record['analytic_coverage_lower_exact'])==F(39,40)**2
    return criticals,calls


def check_node(node,geometry,criticals):
    box=[[F(x) for x in pair] for pair in node['box']]
    assert len(box)==geometry['rank'] and all(-6<=a<b<=6 for a,b in box)
    contains_numeric(node['mass_interval'],normal_box_mass(box))
    mass=interval_pair(node['mass_interval'])
    assert 0<=mass[0]<=mass[1]<=1
    assert len(node['cdf_enclosures'])==len(criticals)==len(node['intrinsic_bounds'])
    original=[]
    for c,item,bounds in zip(criticals,node['cdf_enclosures'],node['intrinsic_bounds']):
        assert F(item['critical_exact'])==c
        lo,hi=envelope_range(geometry,c,box)
        rlo,rhi=interval_pair(item['r_interval'])
        assert 0<=rlo and m(rlo)<=lo+mp.mpf('1e-65') and m(rhi)>=hi-mp.mpf('1e-65')
        qlo,qhi=interval_pair(item['chi_square_argument_interval'])
        assert 0<=qlo<=geometry['degrees']*rlo*rlo
        assert qhi>=geometry['degrees']*rhi*rhi
        sflo,sfhi=interval_pair(item['survival_interval'])
        assert 0<=sflo<=sfhi<=1
        assert m(sflo)<=chi_square_survival(m(qhi),geometry['degrees'])+mp.mpf('1e-65')
        assert m(sfhi)>=chi_square_survival(m(qlo),geometry['degrees'])-mp.mpf('1e-65')
        integral=interval_pair(item['integral_interval'])
        assert integral[0]<=mass[0]*sflo and integral[1]>=mass[1]*sfhi
        assert 0<=integral[0]<=integral[1]<=1
        assert integral==interval_pair(bounds)
        original.append(integral)
    return box,original


def check_partition(saved,geometry,criticals):
    assert saved['geometry']['rank']==geometry['rank']
    assert [F(v) for v in saved['critical_values_exact']]==criticals
    assert F(saved['radius_exact'])==6
    nodes=saved['nodes']
    assert [n['id'] for n in nodes]==list(range(len(nodes)))
    boxes,originals={},{}
    for node in nodes:
        boxes[node['id']],originals[node['id']]=check_node(node,geometry,criticals)
    assert boxes[0]==[[F(-6),F(6)] for _ in range(geometry['rank'])]
    assert nodes[0]['parent_id'] is None
    leaves={0};current={0:list(originals[0])};children={};heap=[]
    heapq.heappush(heap,(-max(b-a for a,b in originals[0]),0))
    next_id=1
    for index,step in enumerate(saved['split_trace'],1):
        assert step['step_index']==index
        priority,parent=heapq.heappop(heap)
        assert parent in leaves and step['parent_id']==parent and F(step['priority_width_exact'])==-priority
        box=boxes[parent]
        axis=max(range(geometry['rank']),key=lambda j:(box[j][1]-box[j][0],-j))
        mid=sum(box[axis],F(0))/2
        assert step['axis']==axis and F(step['midpoint_exact'])==mid
        ids=step['children_ids']
        assert ids==[next_id,next_id+1] and nodes[parent]['children']==ids
        for side,child in enumerate(ids):
            target=[pair[:] for pair in box]
            target[axis]=[box[axis][0],mid] if side==0 else [mid,box[axis][1]]
            assert boxes[child]==target and nodes[child]['parent_id']==parent
            current[child]=list(originals[child]);leaves.add(child)
            heapq.heappush(heap,(-max(b-a for a,b in originals[child]),child))
        children[parent]=ids;leaves.remove(parent);next_id+=2
        here=parent
        while here is not None:
            if here in children:
                first,second=children[here]
                new=[]
                for raw,a,b in zip(originals[here],current[first],current[second]):
                    lo=max(raw[0],a[0]+b[0]);hi=min(raw[1],a[1]+b[1])
                    assert lo<=hi
                    new.append((lo,hi))
                current[here]=new
            here=nodes[here]['parent_id']
        assert [interval_pair(v) for v in step['root_inside_bounds_after']]==current[0]
        assert step['step_seconds']>=0
    assert next_id==len(nodes) and sorted(leaves)==saved['leaf_ids']
    assert len(leaves)==len(saved['split_trace'])+1==saved['leaf_count']<=65536
    assert saved['step_count']==len(saved['split_trace'])
    for node in nodes:
        assert [interval_pair(v) for v in node['effective_bounds']]==current[node['id']]
        assert bool(node['children'])==(node['id'] not in leaves)
    root=current[0]
    tail=1-interval_pair(nodes[0]['mass_interval'])[0]
    assert F(saved['tail_mass_upper_exact'])==tail and 0<=tail<=F(1,10**6)
    assert [interval_pair(v) for v in saved['inside_probability_bounds']]==root
    assert [interval_pair(v) for v in saved['probability_bounds']]==[(a,min(F(1),b+tail)) for a,b in root]
    width=max(b-a for a,b in root)
    assert F(saved['maximum_inside_width_exact'])==width
    assert saved['target_precision_met']==(width<=F(1,10000) and tail<=F(1,1000000))
    cost=saved['cost_counts']
    assert cost['node_enclosure_count']==len(nodes)
    assert cost['conditional_survival_interval_requests']==len(nodes)*5
    assert cost['response_calls']==cost['simulation_calls']==0
    assert cost['sf_scalar_cache_misses_since_initialization']+cost['sf_scalar_cache_hits_since_initialization']==len(nodes)*10
    assert cost['normal_endpoint_cache_misses_since_initialization']+cost['normal_endpoint_cache_hits_since_initialization']==len(nodes)*2*geometry['rank']
    # Exact geometric volume also checks the final partition without summing parents.
    volume=sum((__import__('functools').reduce(lambda x,y:x*y,(b-a for a,b in boxes[i]),F(1)) for i in leaves),F(0))
    assert volume==F(12)**geometry['rank']
    return {'nodes_checked':len(nodes),'leaf_boxes_checked':len(leaves),
            'split_steps_replayed_exactly':len(saved['split_trace']),
            'conditional_probability_records_checked':len(nodes)*5,
            'independent_volume_exact':str(volume),'internal_width_exact':str(width),
            'tail_upper_exact':str(tail),'critical_values_exact':[str(c) for c in criticals]}


def check_run(result,state):
    assert result['status']=='completed' and result['rank']==state['geometry']['rank']
    assert result['design_count']==result['sample_count']==9 and result['residual_degrees_of_freedom']==9-result['rank']
    assert result['shared_seconds_limit']==120 and result['live_leaf_limit']==65536
    assert F(result['truncation_radius_exact'])==6 and F(result['inside_width_target_exact'])==F(1,10000)
    assert F(result['tail_target_exact'])==F(1,1000000)
    summary=result['final_summary']
    for name,value in summary.items():
        assert state[name]==value,name
    assert result['critical_values_exact']==state['critical_values_exact']
    assert len(result['timed_split_trace'])==len(state['split_trace'])
    initial=result['initial_summary']
    initial_bounds=[interval_pair(v) for v in state['nodes'][0]['intrinsic_bounds']]
    assert initial['leaf_count']==1 and initial['step_count']==0
    assert [interval_pair(v) for v in initial['inside_probability_bounds']]==initial_bounds
    assert F(initial['tail_mass_upper_exact'])==F(state['tail_mass_upper_exact'])
    tail=F(state['tail_mass_upper_exact'])
    assert [interval_pair(v) for v in initial['probability_bounds']]==[(a,min(F(1),b+tail)) for a,b in initial_bounds]
    assert F(initial['maximum_inside_width_exact'])==max(b-a for a,b in initial_bounds)
    previous=result['geometry_baseline_and_partition_initialization_seconds']
    previous_bounds=initial_bounds
    overruns=0
    for index,(timed,step) in enumerate(zip(result['timed_split_trace'],state['split_trace']),1):
        assert index<65536 and max(b-a for a,b in previous_bounds)>F(1,10000)
        assert timed['split']==step
        before,after=timed['before_seconds'],timed['after_seconds']
        assert 0<=previous<=before<120 and before<=after
        assert abs(timed['atomic_step_seconds']-(after-before))<1e-10
        assert step['step_seconds']<=timed['atomic_step_seconds']+1e-9
        assert timed['leaf_count_after']==index+1
        bounds=[interval_pair(v) for v in step['root_inside_bounds_after']]
        assert timed['inside_probability_bounds_after']==step['root_inside_bounds_after']
        assert F(timed['maximum_inside_width_exact_after'])==max(b-a for a,b in bounds)
        overruns+=before<120<=after
        previous=after
        previous_bounds=bounds
    elapsed=result['compute_seconds']
    assert elapsed>=previous and abs(result['deadline_overrun_seconds']-max(0,elapsed-120))<1e-9
    assert overruns==result['splits_started_before_deadline_and_finished_after']<=1
    reason='precision_target_met' if summary['target_precision_met'] else ('leaf_budget_exhausted' if summary['leaf_count']>=65536 else 'time_budget_exhausted')
    assert result['stop_reason']==reason
    if reason=='time_budget_exhausted':assert elapsed>=120
    for key in ('new_scalar_responses','old_response_values_parsed','new_statistical_fits','new_recommendations','new_performance_evaluations','real_domain_calibrations','random_generator_calls'):
        assert result[key]==0
    return {'stop_reason':reason,'compute_seconds':elapsed,'atomic_deadline_overruns':overruns}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save_new(path,record):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as stream:
        json.dump(record,stream,ensure_ascii=False,indent=2)
        stream.write('\n')


def full_audit(source,reference_output):
    source=Path(source).resolve()
    start=time.monotonic()
    complete=read_json(source/'complete.json')
    assert complete['status']=='completed' and complete['formal_geometry_executions']==2
    for name,expected in complete['files'].items():
        path=(source/name).resolve()
        assert path.is_relative_to(source)
        assert sha(path)==expected,name
    protocol=read_json(source/'protocol.json')
    assert protocol['ranks_in_execution_order']==[1,2] and protocol['formal_executions_per_rank']==1
    assert protocol['five_c_values_share_partition_and_geometry_seconds_limit'] is True
    assert protocol['seconds_per_geometry_including_preparation']==120
    assert protocol['max_live_leaves_per_geometry']==65536
    assert F(protocol['radius_exact'])==6 and protocol['fixed_c_prefix_exact']==['0','2','4','8']
    assert F(protocol['inside_width_target_exact'])==F(1,10000) and F(protocol['tail_target_exact'])==F(1,1000000)
    for name,expected in protocol['source_hashes'].items():
        assert sha(ROOT/name)==sha(source/'source_snapshot'/name)==expected,name
    for name,expected in protocol['pre_execution_evidence_hashes'].items():
        assert sha(ROOT/name)==expected,name
    events=[json.loads(line) for line in (source/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [(x['event'],x['rank']) for x in events]==[('geometry_started',1),('geometry_completed',1),('geometry_started',2),('geometry_completed',2)]
    summary=read_json(source/'summary.json')
    assert summary['status']=='completed' and summary['formal_geometry_executions']==2
    assert summary['no_claim_of_high_dimensional_or_performance_success'] is True
    checks=[];reference_inputs=[];numeric_intervals={}
    with mp.workdps(90):
        for rank in (1,2):
            directory=source/f'rank{rank}'
            bindings=read_json(directory/'complete.json')
            assert bindings['status']=='completed' and bindings['rank']==rank
            for name,expected in bindings['files'].items():
                assert sha(directory/name)==expected
            g_saved=read_json(directory/'geometry.json')
            geometry=check_geometry(g_saved,rank)
            c_values,calibration_checks=check_baseline(read_json(directory/'baseline.json'),geometry)
            state=read_json(directory/'partition.json')
            assert state['geometry']==g_saved
            check=check_partition(state,geometry,c_values)
            result=read_json(directory/'result.json')
            check.update(check_run(result,state))
            assert bindings['stop_reason']==result['stop_reason']==events[2*rank-1]['stop_reason']
            assert events[2*rank-1]['compute_seconds']==result['compute_seconds']
            assert summary['geometries'][rank-1]=={k:v for k,v in result.items() if k not in ('timed_split_trace','initial_summary')}
            cost=read_json(directory/'costs.json')
            assert cost['compute_seconds']==result['compute_seconds']
            assert cost['geometry_baseline_and_partition_initialization_seconds']==result['geometry_baseline_and_partition_initialization_seconds']
            assert cost['state_conversion_and_four_artifact_writes_seconds']>=0
            assert cost['serialization_excludes_this_cost_file_and_hash_binding'] is True
            check.update(rank=rank,quantile_cdf_records_independently_checked=calibration_checks,
                         production_total_probability_bounds=state['probability_bounds'])
            checks.append(check);reference_inputs.append((geometry,c_values))
            for c,bounds in zip(c_values,state['probability_bounds']):
                numeric_intervals[(rank,str(c))]=interval_pair(bounds)
    zeros=('new_scalar_responses','old_response_values_parsed','new_statistical_fits','new_recommendations','new_performance_evaluations','real_domain_calibrations','random_generator_calls')
    for obj in (protocol,summary,complete):
        assert all(obj[name]==0 for name in zeros)
    audit_seconds=time.monotonic()-start
    references=run_references(reference_inputs)
    reference_mismatches=[]
    with mp.workdps(50):
        for row in references['rows']:
            lo,hi=numeric_intervals[(row['rank'],row['critical_exact'])]
            row['production_probability_bounds']=[str(lo),str(hi)]
            row['comparison_scope']='Numerical reference consistency only; no certified quadrature error was asserted.'
            if row['status']=='both_fixed_orders_completed':
                val=mp.mpf(row['estimates'][-1]['value'])
                difference=mp.mpf(row['absolute_order_difference'])
                tail=mp.mpf(row['outside_box_probability_reference'])
                row['last_order_plus_tail_and_order_difference_intersects_production']=bool(val+tail+difference>=m(lo) and val-difference<=m(hi))
                if not row['last_order_plus_tail_and_order_difference_intersects_production']:
                    reference_mismatches.append([row['rank'],row['critical_exact']])
    references['checked_at_utc']=datetime.now(timezone.utc).isoformat()
    references['audit_source_sha256']=sha(__file__)
    references['source_complete_sha256']=sha(source/'complete.json')
    save_new(reference_output,references)
    unfinished=sum(row['status']!='both_fixed_orders_completed' for row in references['rows'])
    status='passed_numeric_validity_with_reference_budget_exit' if unfinished else 'passed_numeric_validity_and_all_reference_orders_completed'
    if reference_mismatches:
        status='numeric_validity_checked_reference_discrepancy_requires_review'
    return {'status':status,'audit_mode':'full','checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'source_directory':source.relative_to(ROOT).as_posix(),
            'source_complete_sha256':sha(source/'complete.json'),'summary_sha256':sha(source/'summary.json'),
            'protocol_sha256':sha(source/'protocol.json'),'events_sha256':sha(source/'events.jsonl'),
            'output_sha256':complete['files'],'production_source_hashes':protocol['source_hashes'],
            'audit_source_sha256':sha(__file__),'geometry_checks':checks,
            'reference_path':Path(reference_output).resolve().relative_to(ROOT).as_posix(),
            'reference_sha256':sha(reference_output),'reference_status':references['status'],
            'reference_conditions_retained':len(references['rows']),'reference_conditions_unfinished':unfinished,
            'reference_discrepancies':reference_mismatches,
            'new_scalar_responses':0,'raw_response_values_parsed':0,'performance_results_parsed':0,
            'new_statistical_fits':0,'new_recommendations':0,'rng_calls':0,
            'exact_scope':'All M/C identities, complete tree/leaf partition and volumes, every intrinsic/current intersection and split priority, all five aggregate CDF intervals and tail accounting, quantile brackets/actions and c0 ceiling, source/hash/event identities.',
            'high_precision_scope':'90-digit independent actual directions, Gaussian box masses and chi-square SF endpoint containment with numerical tolerance 1e-65; not a second whole-box outward arithmetic proof.',
            'reference_scope':'All ten conditions retained; 50-digit GL32/48 on the separate reference box and 180-second shared budget. Order differences are numerical diagnostics, not rigorous errors.',
            'elapsed_seconds_all_record_checks':audit_seconds,
            'elapsed_seconds_reference_phase':references['elapsed_seconds'],
            'elapsed_seconds_total':time.monotonic()-start}


def _synthetic_partition_fixture(rank):
    """A deliberately loose three-node test record, independently constructed."""
    geometry=public_geometry(rank)
    criticals=list(map(F,(0,2,4,8,10)))
    root=[[F(-6),F(6)] for _ in range(rank)]
    left=[x[:] for x in root];left[0]=[F(-6),F(0)]
    right=[x[:] for x in root];right[0]=[F(0),F(6)]
    nodes=[]
    for index,box in enumerate((root,left,right)):
        actual=F(mp.nstr(normal_box_mass(box),85))
        scale=10**60
        lower=F(actual.numerator*scale//actual.denominator,scale)
        upper=lower+F(1,scale)
        mass=[str(lower),str(upper)]
        records=[{'critical_exact':str(c),'r_interval':['0','100'],
                  'chi_square_argument_interval':['0',str(10000*geometry['degrees'])],
                  'survival_interval':['0','1'],'integral_interval':['0',str(upper)]} for c in criticals]
        bounds=[['0',str(upper)] for c in criticals]
        nodes.append({'id':index,'parent_id':None if index==0 else 0,
                      'box':[[str(a),str(b)] for a,b in box],'mass_interval':mass,
                      'cdf_enclosures':records,'intrinsic_bounds':bounds,
                      'effective_bounds':bounds,'children':[1,2] if index==0 else []})
    root_hi=min(F(nodes[0]['mass_interval'][1]),F(nodes[1]['mass_interval'][1])+F(nodes[2]['mass_interval'][1]))
    nodes[0]['effective_bounds']=[['0',str(root_hi)] for _ in criticals]
    tail=1-F(nodes[0]['mass_interval'][0])
    step={'step_index':1,'parent_id':0,'priority_width_exact':nodes[0]['mass_interval'][1],
          'axis':0,'midpoint_exact':'0','children_ids':[1,2],
          'root_inside_bounds_after':nodes[0]['effective_bounds'],'step_seconds':0}
    return geometry,criticals,{
        'geometry':{'rank':rank},'critical_values_exact':[str(c) for c in criticals],
        'radius_exact':'6','nodes':nodes,'leaf_ids':[1,2],'split_trace':[step],
        'leaf_count':2,'step_count':1,'inside_probability_bounds':nodes[0]['effective_bounds'],
        'probability_bounds':[['0',str(min(F(1),root_hi+tail))] for _ in criticals],
        'tail_mass_upper_exact':str(tail),'maximum_inside_width_exact':str(root_hi),
        'target_precision_met':False,
        'cost_counts':{'node_enclosure_count':3,'conditional_survival_interval_requests':15,
                       'sf_scalar_cache_misses_since_initialization':30,'sf_scalar_cache_hits_since_initialization':0,
                       'normal_endpoint_cache_misses_since_initialization':6*rank,'normal_endpoint_cache_hits_since_initialization':0,
                       'response_calls':0,'simulation_calls':0}}


def fixtures():
    start = time.monotonic()
    checks = []
    with mp.workdps(90):
        for rank in (1, 2):
            g = public_geometry(rank)
            for i in range(rank):
                for j in range(rank):
                    assert sum(g['M'][i][k]*g['C'][k][j] for k in range(rank)) == F(i == j)
            assert g['M'][0][0] > 0 and all(v > 0 for v in g['h'])
            if rank == 2:
                assert g['M'][0][1] == g['C'][0][1] == 0
            dirs = numeric_directions(g)
            for index, h in enumerate(g['h']):
                lo, hi = sqrt_bounds(h)
                assert lo*lo <= h <= hi*hi
                assert g['h'][index] == g['h'][-index-1]
            # A deliberately nonuniform synthetic box exercises signs and clipping.
            box = [[F(-3, 2), F(1, 3)]] + ([[F(-1, 5), F(7, 4)]] if rank == 2 else [])
            for critical in (F(0), F(2), F(8)):
                lo, hi = envelope_range(g, critical, box)
                for mask in range(1 << rank):
                    z = [m(box[j][(mask >> j) & 1]) for j in range(rank)]
                    point = max([mp.mpf(0)] + [(k-sum(a*v for a, v in zip(d,z)))/(m(critical)+k)
                                                for d,k in dirs])
                    assert lo-mp.mpf('1e-80') <= point <= hi+mp.mpf('1e-80')
                assert chi_square_survival(g['degrees']*hi*hi,g['degrees']) <= chi_square_survival(g['degrees']*lo*lo,g['degrees'])
            checks.append({'rank': rank, 'exact_inverse': True, 'symmetry': True,
                           'positive_variance': True, 'synthetic_box_corners': 3*(1 << rank)})
        for df in (1, 2, 7, 8):
            assert chi_square_survival(0,df) == 1
            assert chi_square_survival(mp.mpf(2),df) > chi_square_survival(mp.mpf(8),df)
        for df in (7,8):
            for x in (mp.mpf('0.001'),mp.mpf(2),mp.mpf(16)):
                assert abs(_sf_reference_fast(x,df)-chi_square_survival(x,df)) < mp.mpf('1e-80')
        nodes,weights=mp.gauss_quadrature(3,'legendre')
        actual=_gauss_integral(lambda x:x**4,mp.mpf(-2),mp.mpf(3),list(zip(nodes,weights)),time.monotonic()+2)
        assert abs(actual-55) < mp.mpf('1e-80')
        lines=[(mp.mpf(0),mp.mpf(0),mp.mpf(0)),(-mp.mpf(1),mp.mpf(1),mp.mpf(0))]
        assert _inner_cuts(lines,mp.mpf(1),mp.mpf(2)) == [mp.mpf(-2),mp.mpf(1),mp.mpf(2)]
        assert abs(normal_box_mass([[F(-1),F(1)]])-mp.erf(1/mp.sqrt(2))) < mp.mpf('1e-80')
        for rank in (1,2):
            geometry,criticals,synthetic=_synthetic_partition_fixture(rank)
            checked=check_partition(synthetic,geometry,criticals)
            assert checked['nodes_checked']==3 and checked['split_steps_replayed_exactly']==1
            malformed=json.loads(json.dumps(synthetic))
            malformed['nodes'][1]['box'][0][1]='1/2'
            try:
                check_partition(malformed,geometry,criticals)
            except AssertionError:
                pass
            else:
                raise AssertionError('A malformed child box was not rejected')
    return {'status': 'passed', 'audit_mode': 'synthetic_fixtures', 'checks': checks,
            'independent_three_node_partition_cases':2,'malformed_child_box_rejections':2,
            'independent_chi_square_recurrence_reference_points':6,
            'gauss_rule_polynomial_identity_checked':True,
            'new_scalar_responses': 0, 'rng_calls': 0, 'formal_integrals_run': 0,
            'performance_results_parsed': 0, 'elapsed_seconds': time.monotonic()-start}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['fixtures','full'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--reference-output',type=Path,default=ROOT/'reviews/directional_quantile_reference_integrals.json')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.mode=='fixtures':
        result=fixtures()
    else:
        if args.source is None:parser.error('--source is required for full mode')
        if args.reference_output.exists():raise FileExistsError(args.reference_output)
        result=full_audit(args.source,args.reference_output)
    result['checked_at_utc'] = datetime.now(timezone.utc).isoformat()
    result['audit_source_sha256'] = sha(__file__)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
