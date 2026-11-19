"""Outward integration of a fixed Gaussian procedure's sufficient success event.

The integral is P(parameter cover contains truth AND the recommendation
attains the prescribed geometric target). Its lower endpoint also bounds
actual safe success from below. Its upper endpoint does not bound actual
success from above. No observed responses are required or generated.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
import heapq
from functools import lru_cache

from .certified_numeric import Interval, normal_cdf_interval, pi_interval
from .attainment_distributions import (chi_square_density_interval, chi_square_mass_interval,
    chi_square_tail_interval, verified_single_look_constants, Z_PLUS)
from .location_scale_reference import _rational


def _interval(lower, upper):
    return Interval(Interval.point(lower).lo, Interval.point(upper).hi)


def _unit(value):
    return Interval(max(Decimal(0), min(Decimal(1), value.lo)),
                    max(Decimal(0), min(Decimal(1), value.hi)))


def _json_interval(value):
    return [str(F(value.lo)), str(F(value.hi))]


@lru_cache(maxsize=1)
def _phi_zero():
    return 1/(2*pi_interval()).sqrt()


def _phi_at(value):
    return _phi_zero()*(-Interval.point(value).square()/2).exp()


def _normal_bounds(A, B, left, right):
    """Phi(A-B sqrt(q)), its range, and absolute first/second derivatives."""
    argument = A-B*_interval(left,right).sqrt()
    probability = normal_cdf_interval(argument)
    lo,hi = F(argument.lo),F(argument.hi)
    closest = F(0) if lo <= 0 <= hi else min(abs(lo),abs(hi))
    phi_upper = _phi_at(closest).hi
    candidates = [abs(lo),abs(hi)]
    if lo <= -1 <= hi or lo <= 1 <= hi:
        candidates.append(F(1))
    zphi_upper = max((Interval.point(point)*_phi_at(point)).hi for point in candidates)
    magnitude = max(abs(F(B.lo)),abs(F(B.hi)))
    root_left = Interval.point(left).sqrt()
    first = Interval.point(magnitude)*Interval.point(phi_upper)/(2*root_left)
    second = Interval.point(magnitude)*Interval.point(phi_upper)/(4*Interval.point(left)*root_left)
    second = second + Interval.point(magnitude*magnitude)*Interval.point(zphi_upper)/(4*Interval.point(left))
    return probability, F(first.hi), F(second.hi)


def _line_at_variance(curve, variance):
    for line in curve['segments']:
        if line['left']**2 <= variance <= line['right']**2:
            return line
    raise ValueError('The complete parameter variance is outside the supplied curve')


def _line_at_least(line, variance, level):
    """Exact comparison I+S sqrt(variance)>=level, S<0, without sqrt."""
    margin = line['intercept']-level
    if margin < 0:
        return False
    return margin*margin >= line['slope']**2*variance


def integration_segments(curve, *, theta, variance, precision, degrees, theta_max, variance_max,
                         theta_min=F(-1,5),variance_min=F(1,2),cutoff=F(256)):
    theta,variance,precision,theta_min,theta_max,variance_min,variance_max,cutoff = map(
        _rational,(theta,variance,precision,theta_min,theta_max,variance_min,variance_max,cutoff))
    if not theta_min <= theta <= theta_max or not 0 < variance_min <= variance <= variance_max or precision <= 0:
        raise ValueError('Positive precision and a source inside the full public parameter domain are required')
    if curve.get('z_plus') != Z_PLUS or type(curve.get('attainable')) is not bool:
        raise ValueError('The curve must use the same independently verified fixed quantile upper bound')
    if not curve['r_bounds'][0]**2 <= variance_min <= variance_max <= curve['r_bounds'][1]**2:
        raise ValueError('The curve must cover the complete public variance domain')
    critical = verified_single_look_constants(degrees)
    if not curve['attainable']:
        if curve['segments']:
            raise ValueError('An unattainable curve cannot contain active lines')
        return []
    if not curve['segments'] or curve['segments'][0]['left'] != curve['r_bounds'][0] or curve['segments'][-1]['right'] != curve['r_bounds'][1]:
        raise ValueError('An attainable curve needs a complete nonempty partition')
    for index,line in enumerate(curve['segments']):
        if not line['left'] < line['right'] or line['slope'] >= 0:
            raise ValueError('Curve segments must have positive length and negative slope')
        if index:
            previous = curve['segments'][index-1]
            cross = line['left']
            if previous['right'] != cross or previous['intercept']+previous['slope']*cross != line['intercept']+line['slope']*cross:
                raise ValueError('The curve must be continuous with no gaps or overlaps')
    student,chi = F(critical['student_upper_critical']),F(critical['chi_square_lower_critical'])
    if cutoff <= chi:
        raise ValueError('The integration cutoff must exceed the lower variance critical value')
    breaks = {chi,cutoff}
    variance_cap = variance_max*chi/variance
    if chi < variance_cap < cutoff:
        breaks.add(variance_cap)
    # Every change of active line or of either location branch has a rational
    # r=sqrt(a) boundary and therefore a rational q=chi*r^2/variance boundary.
    for line in curve['segments']:
        for r in (line['left'],line['right']):
            point = chi*r*r/variance
            if chi < point < min(cutoff,variance_cap):
                breaks.add(point)
        for level in (theta,theta_max):
            r = (level-line['intercept'])/line['slope']
            if r >= 0 and line['left'] <= r <= line['right']:
                point = chi*r*r/variance
                if chi < point < min(cutoff,variance_cap):
                    breaks.add(point)
    ordered = sorted(breaks)
    D = Interval.point(student)/Interval.point(degrees).sqrt()
    segments = []
    for left,right in zip(ordered,ordered[1:]):
        middle = (left+right)/2
        capped = middle >= variance_cap
        a = variance_max if capped else variance*middle/chi
        line = _line_at_variance(curve,a)
        if _line_at_least(line,a,theta_max):
            branch = 'unbounded_location'
        elif not _line_at_least(line,a,theta):
            branch = 'zero_success'
        else:
            branch = 'finite_location'
        multiplier = Interval.point(precision/variance).sqrt()
        if capped:
            A = (Interval.point(line['intercept']-theta)+Interval.point(line['slope'])*Interval.point(variance_max).sqrt())*multiplier
            B = D
        else:
            A = Interval.point(line['intercept']-theta)*multiplier
            B = D-Interval.point(line['slope'])*Interval.point(precision/chi).sqrt()
        segments.append({'left':left,'right':right,'branch':branch,'variance_capped':capped,
                         'active_line':{key:line[key] for key in ('intercept','slope','design_key')},
                         'A':A,'B':B,'D':D})
    return segments


def _conditional_probability(segment, q):
    lower_argument = -segment['D']*Interval.point(q).sqrt()
    lower = normal_cdf_interval(lower_argument)
    if segment['branch']=='unbounded_location':
        return _unit(1-lower)
    upper = normal_cdf_interval(segment['A']-segment['B']*Interval.point(q).sqrt())
    return _unit(upper-lower)


def leaf_enclosure(segment, left, right, degrees):
    """A smooth-branch midpoint enclosure intersected with a probability range.

    Branch values at isolated breakpoints may differ; the smooth extension
    is integrated there since chi-square assigns zero mass to those points.
    """
    left,right = F(left),F(right)
    if not 0 < left < right or not segment['left'] <= left < right <= segment['right']:
        raise ValueError('A positive interval within one proved smooth segment is required')
    if segment['branch']=='zero_success':
        return {'left':left,'right':right,'branch':segment['branch'],'segment':segment,
                'lower':F(0),'upper':F(0),'midpoint_integrand':Interval.point(0),'second_derivative_bound':F(0),
                'conditional_range':Interval.point(0),'components':None,'method':'identically_zero_on_open_segment'}
    middle,width = (left+right)/2,right-left
    ell,ell1,ell2 = _normal_bounds(Interval.point(0),segment['D'],left,right)
    if segment['branch']=='unbounded_location':
        conditional = _unit(1-ell)
        g1,g2 = ell1,ell2
    else:
        upper,upper1,upper2 = _normal_bounds(segment['A'],segment['B'],left,right)
        conditional = _unit(upper-ell)
        g1,g2 = upper1+ell1,upper2+ell2
    density = chi_square_density_interval(_interval(left,right),degrees)
    shape = F(degrees,2)-1
    k1 = max(abs(shape/left-F(1,2)),abs(shape/right-F(1,2)))
    candidates = [left,right]
    critical = 2*(shape-1)
    if left <= critical <= right:
        candidates.append(critical)
    k2 = max(abs(shape*(shape-1)/(q*q)-shape/q+F(1,4)) for q in candidates)
    M2 = Interval.point(density.hi)*(Interval.point(g2)+2*Interval.point(k1*g1)+Interval.point(k2)*Interval.point(conditional.hi))
    second_upper = F(M2.hi)
    midpoint = _conditional_probability(segment,middle)*chi_square_density_interval(middle,degrees)
    error = second_upper*width**3/24
    midpoint_integral = Interval.point(width)*midpoint+_interval(-error,error)
    mass = chi_square_mass_interval(left,right,degrees)
    direct = conditional*mass
    lower = max(F(0),F(midpoint_integral.lo),F(direct.lo))
    upper = min(F(midpoint_integral.hi),F(direct.hi),F(mass.hi))
    if lower > upper:
        raise ArithmeticError('Independent valid integral enclosures have an empty intersection')
    return {'left':left,'right':right,'branch':segment['branch'],'segment':segment,
            'lower':lower,'upper':upper,'midpoint_integrand':midpoint,'second_derivative_bound':second_upper,
            'conditional_range':conditional,'mass':mass,
            'components':{'G0':F(conditional.hi),'G1':g1,'G2':g2,'fmax':F(density.hi),'K1':k1,'K2':k2},
            'method':'smooth_midpoint_second_derivative_intersected_with_probability_range'}


def _serialized_segment(segment):
    return {'left':str(segment['left']),'right':str(segment['right']),'branch':segment['branch'],
            'variance_capped':segment['variance_capped'],
            'active_line':{key:(value if key=='design_key' else str(value)) for key,value in segment['active_line'].items()},
            'A_interval':_json_interval(segment['A']),'B_interval':_json_interval(segment['B']),
            'D_interval':_json_interval(segment['D'])}


def integrate_success(curve, *, theta, variance, precision, degrees, theta_max=F(3,10),variance_max=F(8,5),
                      theta_min=F(-1,5),variance_min=F(1,2),cutoff=F(256),max_leaves=4096,tolerance=F(1,10**6),progress=None):
    tolerance = _rational(tolerance)
    if type(max_leaves) is not int or not 1 <= max_leaves <= 4096 or tolerance <= 0:
        raise ValueError('The declared work bound and absolute error target must be positive')
    segments = integration_segments(curve,theta=theta,variance=variance,precision=precision,degrees=degrees,
                                    theta_min=theta_min,variance_min=variance_min,
                                    theta_max=theta_max,variance_max=variance_max,cutoff=cutoff)
    tail = chi_square_tail_interval(degrees,cutoff=cutoff)
    # We do not assert success on an unintegrated tail, even when the tail
    # probability itself has a positive lower endpoint.
    tail_upper = F(tail.hi) if curve['attainable'] else F(0)
    if len(segments)>max_leaves:
        raise ValueError('The initial exact smooth partition already exceeds the declared work limit')
    leaves,heap,serial = {},[],0
    for segment_index,segment in enumerate(segments):
        cell = leaf_enclosure(segment,segment['left'],segment['right'],degrees)
        cell['segment_index']=segment_index
        leaves[serial]=cell
        heapq.heappush(heap,(-(cell['upper']-cell['lower']),cell['left'],serial))
        serial+=1
    initial_cell_intervals=[{'left':str(cell['left']),'right':str(cell['right']),
                            'integral_interval':[str(cell['lower']),str(cell['upper'])]} for cell in leaves.values()]
    split_trace=[]
    lower=sum((cell['lower'] for cell in leaves.values()),F(0))
    upper=sum((cell['upper'] for cell in leaves.values()),F(0))+tail_upper
    splits=0
    while upper-lower>tolerance and len(leaves)<max_leaves:
        _,_,identity=heapq.heappop(heap)
        parent=leaves.pop(identity)
        if parent['upper']==parent['lower']:
            leaves[identity]=parent
            break
        midpoint=(parent['left']+parent['right'])/2
        lower-=parent['lower'];upper-=parent['upper']
        children=[]
        for left,right in ((parent['left'],midpoint),(midpoint,parent['right'])):
            cell=leaf_enclosure(parent['segment'],left,right,degrees)
            cell['segment_index']=parent['segment_index']
            leaves[serial]=cell
            heapq.heappush(heap,(-(cell['upper']-cell['lower']),cell['left'],serial))
            lower+=cell['lower'];upper+=cell['upper'];serial+=1
            children.append({'left':str(left),'right':str(right),'integral_interval':[str(cell['lower']),str(cell['upper'])]})
        splits+=1
        split_trace.append({'split':splits,'parent_left':str(parent['left']),'parent_right':str(parent['right']),
                            'parent_uncertainty':str(parent['upper']-parent['lower']),'children':children})
        if progress is not None and splits%256==0:
            progress({'leaves':len(leaves),'width':float(upper-lower)})
    serialized=[]
    for cell in sorted(leaves.values(),key=lambda row:row['left']):
        serialized.append({'left':str(cell['left']),'right':str(cell['right']),'segment_index':cell['segment_index'],
                           'branch':cell['branch'],'integral_interval':[str(cell['lower']),str(cell['upper'])],
                           'midpoint_integrand_interval':_json_interval(cell['midpoint_integrand']),
                           'second_derivative_bound_exact':str(cell['second_derivative_bound']),
                           'conditional_probability_range':_json_interval(cell['conditional_range']),
                           'chi_square_mass_interval':_json_interval(cell['mass']) if 'mass' in cell else None,
                           'derivative_bound_components':{key:str(value) for key,value in cell['components'].items()} if cell['components'] else None,
                           'method':cell['method']})
    return {'integral_event':'parameter coverage and geometric target attainment under the declared fixed-look procedure',
            'integral_interval':[str(lower),str(min(F(1),upper))],
            'actual_safe_success_probability_lower_exact':str(lower),
            'integral_upper_is_not_actual_success_upper':True,
            'integral_width_exact':str(upper-lower),'tolerance_exact':str(tolerance),'converged':upper-lower<=tolerance,
            'max_leaves':max_leaves,'leaves':len(leaves),'splits':splits,'tail_success_interval':['0',str(tail_upper)],
            'raw_tail_probability_interval':_json_interval(tail),'tail_cutoff':str(cutoff),
            'initial_segments':[_serialized_segment(segment) for segment in segments],
            'initial_cell_intervals':initial_cell_intervals,'split_trace':split_trace,
            'final_leaves':serialized,'arithmetic':'80-digit outward Decimal and exact rational comparisons',
            'procedure_scope':'single fixed endpoint; exact ideal Gaussian original responses and fixed rational critical constants',
            'new_simulation_calls':0}
