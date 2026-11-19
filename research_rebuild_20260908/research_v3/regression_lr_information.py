"""Reliable full-domain risk support for a fixed-look joint Gaussian LR set.

Floating proposals never determine acceptance. Every supporting affine bound
encloses the tangent of each real concave function allowed by the supplied
coefficient/SSE intervals. Missing common feasible points retain a null lower
bound, not zero. This module neither reads files nor generates observations.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
import math

import numpy as np

from .certified_numeric import Interval
from .regression_information import (
    RegressionPublicProblem, PreparedDesign, RegressionStatistics,
    Z_PLUS, DEFAULT_QUANTUM, _exact, _record, _slab_support)
from .budget_hypervolume import optimal_hypervolume

DEFAULT_OPTIMIZATION_TOLERANCE=F(1,10**8)
DEFAULT_MAX_EVALUATIONS=12


def lr_radius(variance,sse,critical,sample_size):
    """Enclose R(v) and its derivative for exact v>0 and strictly positive W."""
    variance=_exact(variance)
    if variance<=0 or sse.lo<=0: raise ValueError('LR radius requires v>0 and W strictly positive')
    log=(sample_size*variance/sse).log()
    return variance*(critical+sample_size-sample_size*log)-sse,critical-sample_size*log


def affine_envelope_maximum(lines,bounds):
    """Exact maximum of the minimum of finitely many affine upper bounds."""
    if not lines: return None,None
    left,right=bounds
    candidates={left,right}
    for i,(a,b) in enumerate(lines):
        for c,d in lines[:i]:
            if a!=c:
                crossing=(d-b)/(a-c)
                if left<=crossing<=right: candidates.add(crossing)
    values=[(min(a*x+b for a,b in lines),x) for x in sorted(candidates)]
    value=max(v for v,_ in values)
    return value,next(x for v,x in values if v==value)


def _common_affine(value,derivative,point,bounds):
    """Uncertain derivatives give a common global line with explicit padding."""
    lo,hi=F(derivative.lo),F(derivative.hi)
    slope=(lo+hi)/2
    padding=(hi-lo)/2*max(point-bounds[0],bounds[1]-point)
    intercept=F(value.hi)+padding-slope*point
    return (slope,intercept),padding


def _distance_range(estimate,bounds):
    lo,hi=F(estimate.lo),F(estimate.hi);left,right=bounds
    minimum=max(F(0),left-hi,lo-right)
    maximum=max(F(0),left-lo,hi-right)
    return minimum,maximum


def _radius_upper(sse,critical,n,bounds):
    # R has vertex W*exp(c/N)/N and unrestricted maximum W*(exp(c/N)-1).
    exponential=Interval.point(critical/n).exp()
    vertex=sse*exponential/n
    if vertex.hi<=bounds[0]: result=lr_radius(bounds[0],sse,critical,n)[0]
    elif vertex.lo>=bounds[1]: result=lr_radius(bounds[1],sse,critical,n)[0]
    else: result=sse*(exponential-1)
    return F(result.hi)


@dataclass(frozen=True)
class _Direction:
    phi: tuple
    geometry: tuple
    scale: F
    offset: F
    mean: Interval


def _point_evidence(direction,point,estimates,sse,critical,n,inverse,bounds):
    radius,dr=lr_radius(point,sse,critical,n)
    h,w,_,conditional=direction.geometry;c=inverse[0][0]
    _,maximum_distance=_distance_range(estimates[0],bounds)
    if F(radius.lo)<maximum_distance**2/c:
        return {'common_feasible':False,'lower':None,'line':None,'branch':'slice_not_proved_common_feasible'}
    # For every possible bhat, its nearest-intercept projection is feasible.
    clamped=Interval(max(Interval.point(bounds[0]).lo,min(Interval.point(bounds[1]).lo,estimates[0].lo)),
                     max(Interval.point(bounds[0]).hi,min(Interval.point(bounds[1]).hi,estimates[0].hi)))
    noise=Z_PLUS*direction.scale*Interval.point(point).sqrt()
    feasible_value=direction.offset+direction.mean+(w/c)*(clamped-estimates[0])+noise
    lower=F(feasible_value.lo)
    if radius.lo<=0:
        return {'common_feasible':True,'lower':lower,'line':None,'branch':'zero_radius_no_finite_tangent'}
    optimum=estimates[0]+w*(radius/h).sqrt()
    if optimum.lo>=bounds[0] and optimum.hi<=bounds[1]:
        support=direction.mean+(h*radius).sqrt()
        d_support=Interval.point(h).sqrt()/(2*radius.sqrt())
        branch='unrestricted_slab_support'
    elif optimum.lo>=bounds[1] or optimum.hi<=bounds[0]:
        face=bounds[1] if optimum.lo>=bounds[1] else bounds[0]
        displacement=face-estimates[0]
        remaining=radius-displacement.square()/c
        if remaining.lo<0:
            return {'common_feasible':True,'lower':lower,'line':None,'branch':'face_radius_unresolved'}
        support=direction.mean+(w/c)*displacement+(conditional*remaining).sqrt()
        lower=max(lower,F((direction.offset+support+noise).lo))
        if conditional==0:
            d_support=Interval.point(0)
        elif remaining.lo>0:
            d_support=Interval.point(conditional).sqrt()/(2*remaining.sqrt())
        else:
            return {'common_feasible':True,'lower':lower,'line':None,'branch':'zero_face_radius_no_finite_tangent'}
        branch='upper_slab_face' if face==bounds[1] else 'lower_slab_face'
    else:
        return {'common_feasible':True,'lower':lower,'line':None,'branch':'support_branch_unresolved'}
    value=direction.offset+support+noise
    derivative=d_support*dr+Z_PLUS*direction.scale/(2*Interval.point(point).sqrt())
    return {'common_feasible':True,'lower':max(lower,F(value.lo)),
            'value':value,'derivative':derivative,'branch':branch,'line':True}


def _float_proposals(public,design,estimates,sse,critical):
    """Vectorized midpoint optimization used only to propose evaluation points."""
    n=design.sample_size
    midpoint=lambda value:float((F(value.lo)+F(value.hi))/2)
    mean0=midpoint(estimates[0]);w=midpoint(sse);c=float(critical)
    left,right=map(float,public.variance_bounds)
    if not all(math.isfinite(x) for x in (mean0,w,c,left,right)) or w<=0:
        return [F(sum(public.variance_bounds),2)]*len(public.features)
    cov=float(design.inverse_precision[0][0])
    threshold=max(float(public.intercept_bounds[0])-mean0,mean0-float(public.intercept_bounds[1]),0.)**2/cov
    def radius(v): return v*(c+n-n*np.log(n*v/w))-w
    peak=min(right,max(left,w*math.exp(c/n)/n))
    if radius(peak)<=threshold:
        return [F.from_float(peak)]*len(public.features)
    if radius(left)<threshold:
        low,high=left,peak
        for _ in range(55):
            mid=(low+high)/2
            if radius(mid)<threshold: low=mid
            else: high=mid
        left=high
    if radius(right)<threshold:
        low,high=peak,right
        for _ in range(55):
            mid=(low+high)/2
            if radius(mid)<threshold: high=mid
            else: low=mid
        right=low
    h=np.asarray([float(row[0]) for row in design.geometry])
    intercept_cov=np.asarray([float(row[1]) for row in design.geometry])
    conditional=np.asarray([float(row[3]) for row in design.geometry])
    scales=np.asarray([float(s) for s in public.scales])
    lo=np.full(len(h),left);hi=np.full(len(h),right)
    with np.errstate(all='ignore'):
        for _ in range(36):
            mid=(lo+hi)/2;r=np.maximum(radius(mid),0.)
            optimum=mean0+intercept_cov*np.sqrt(r/h)
            face=np.clip(optimum,float(public.intercept_bounds[0]),float(public.intercept_bounds[1]))
            inside=(optimum>=float(public.intercept_bounds[0]))&(optimum<=float(public.intercept_bounds[1]))
            remaining=np.maximum(r-(face-mean0)**2/cov,1e-300)
            dh=np.where(inside,np.sqrt(h)/(2*np.sqrt(np.maximum(r,1e-300))),np.sqrt(conditional)/(2*np.sqrt(remaining)))
            derivative=dh*(c-n*np.log(n*mid/w))+float(Z_PLUS)*scales/(2*np.sqrt(mid))
            lo=np.where(derivative>0,mid,lo);hi=np.where(derivative>0,hi,mid)
    return [min(public.variance_bounds[1],max(public.variance_bounds[0],F.from_float(float(v))))
            if math.isfinite(float(v)) else sum(public.variance_bounds)/2 for v in (lo+hi)/2]


def _calibration(calibration,design):
    if (design.rank!=6 or design.sample_size not in (60,240,960)
            or calibration.get('verified') is not True
            or calibration['sample_size']!=design.sample_size or calibration['regression_rank']!=6
            or calibration['degrees']!=design.degrees or F(calibration['delta'])!=F(1,20)
            or F(calibration['target'])!=F(19,20)):
        raise ValueError('Require source-bound rank-six, fixed-look joint LR calibration')
    low,high=map(F,calibration['cdf_interval_at_upper'])
    critical=_exact(calibration['c_upper'])
    if not F(19,20)<=low<=high<=1 or critical<=0:
        raise ValueError('Critical upper endpoint has not established the required coverage')
    return critical


def recommend_from_snapshot(public,snapshot,design,calibration,*,
                            optimization_tolerance=DEFAULT_OPTIMIZATION_TOLERANCE,
                            max_evaluations_per_design=DEFAULT_MAX_EVALUATIONS,
                            quantum=DEFAULT_QUANTUM):
    """Full design LR risk intervals using at most the declared point budget.

    Caller authenticates old saved sufficient-statistic and preparation sources.
    This function is supplied no world parameter, old decision or old risk grid.
    A lower grid value is null unless a common feasible point was established.
    """
    optimization_tolerance=_exact(optimization_tolerance);quantum=_exact(quantum)
    if optimization_tolerance<=0 or quantum<=0: raise ValueError('Positive exact tolerance and grid are required')
    if type(max_evaluations_per_design) is not int or not 1<=max_evaluations_per_design<=64:
        raise ValueError('Use an integer point-evaluation resource bound in [1,64]')
    if not isinstance(public,RegressionPublicProblem) or not isinstance(design,PreparedDesign) or design.public is not public:
        raise ValueError('Use the matching authenticated public model and prepared design')
    critical=_calibration(calibration,design)
    estimates=tuple(snapshot['coefficient_intervals']);sse=snapshot['sse']
    if len(estimates)!=6 or not all(isinstance(v,Interval) for v in (*estimates,sse)) or sse.lo<0:
        raise ValueError('Require all six coefficient intervals and an outward nonnegative SSE')
    n=design.sample_size
    result={'regression_rank':6,'budget':n,'degrees':design.degrees,'public_identity':public.public_identity,
        'coefficient_estimate_intervals':[_record(x) for x in estimates],'sse_interval':_record(sse),
        'variance_estimate_interval':_record(sse/design.degrees),'critical_upper_exact':str(critical),
        'recommended_keys':[],'accepted_keys':[],'hypervolume_exact':'0','upper_risk_grid':[],'lower_risk_grid':[],
        'per_design_gap_grid':[],'optimization_converged':[],'evaluations_per_design':[],
        'tangent_counts_per_design':[],'proposal_variance_hex':[],'proposal_variance_exact_overrides':{},'additional_variance_points_exact':[],
        'variance_point_trace_scope':'first point is Fraction.from_float(float.fromhex(proposal_variance_hex)) unless key is present in proposal_variance_exact_overrides; additional points are exact rational strings',
        'empty_parameter_intersection':False,'numerical_abstention':False,
        'support_branch_counts':{},'ambiguous_numeric_designs_abstained':0,
        'risk_quantum_exact':str(quantum),'optimization_tolerance_exact':str(optimization_tolerance),
        'max_evaluations_per_design':max_evaluations_per_design,'max_unrounded_gap_exact':None,
        'nonconverged_design_count':0,'missing_finite_lower_count':0,
        'optimization_scope':'common affine upper bounds for every real concave risk function in the supplied statistic intervals; floating proposals are not bounds',
        'lower_scope':'common feasible point value, null when not proved; never zero imputation',
        'grid_gap_scope':'ceil(U/quantum)-floor(L/quantum); can exceed unrounded gap by less than 2*quantum',
        'statistical_scope':'one prescribed fixed response-independent full-rank ideal Gaussian rank-six model; known relative scales; joint delta=1/20; no selection-adjusted or optional-stopping guarantee',
        'numerical_scope':'outward sufficient statistics of authenticated saved binary64 responses; not an ideal-generator proof',
        'new_simulator_calls':0,'saved_response_records_read':0,'statistics_recomputed':False}
    if sse.lo<=0:
        result.update(numerical_abstention=True,status='sse_interval_not_strictly_positive',upper_risk_grid_status='numerical_abstention_no_grid')
        return result
    radius_upper=_radius_upper(sse,critical,n,public.variance_bounds)
    minimum_distance,_=_distance_range(estimates[0],public.intercept_bounds)
    result['global_radius_upper_exact']=str(radius_upper)
    if radius_upper<minimum_distance**2/design.inverse_precision[0][0]:
        result.update(empty_parameter_intersection=True,status='parameter_intersection_proved_empty',upper_risk_grid_status='empty_parameter_intersection_no_numeric_grid')
        return result
    proposals=[min(public.variance_bounds[1],max(public.variance_bounds[0],x))
               for x in _float_proposals(public,design,estimates,sse,critical)]
    bound_noise=Interval.point(public.variance_bounds[1]).sqrt()
    maximum_gap=F(0);branches={};point_branches={};accepted=[]
    span=public.variance_bounds[1]-public.variance_bounds[0]
    for key,(phi,g,scale,offset,proposal) in enumerate(zip(public.features,design.geometry,public.scales,public.offsets,proposals)):
        mean=sum((x*b for x,b in zip(phi,estimates)),Interval.point(0))
        direction=_Direction(phi,g,scale,offset,mean)
        support,coarse_branch=_slab_support(phi,g,design.inverse_precision,estimates,
                                          Interval.point(radius_upper),public.intercept_bounds)
        upper=F((offset+support+Z_PLUS*scale*bound_noise).hi)
        lower=None;lines=[];points=[];argmax=None
        # Adjacent proposals are deterministic and independent of observed success.
        nearby=[proposal]
        for power in range(4,11):
            step=span/F(10**power)
            nearby.extend((max(public.variance_bounds[0],proposal-step),min(public.variance_bounds[1],proposal+step)))
        nearby.extend(public.variance_bounds)
        for iteration in range(max_evaluations_per_design):
            # The exact envelope maximum remains the proof. Its location is
            # rounded only when proposed as a new evaluation point, preventing
            # repeatedly nested rational intersections from growing unchecked.
            proposed_maximum=None if argmax is None else min(public.variance_bounds[1],max(
                public.variance_bounds[0],F.from_float(float(argmax))))
            point=proposed_maximum if proposed_maximum is not None and proposed_maximum not in points else next((x for x in nearby if x not in points),None)
            if point is None: break
            if not public.variance_bounds[0]<=point<=public.variance_bounds[1]:
                raise ArithmeticError('A proposed evaluation point escaped the exact public variance domain')
            points.append(point)
            evidence=_point_evidence(direction,point,estimates,sse,critical,n,design.inverse_precision,public.intercept_bounds)
            point_branches[evidence['branch']]=point_branches.get(evidence['branch'],0)+1
            if evidence['lower'] is not None: lower=evidence['lower'] if lower is None else max(lower,evidence['lower'])
            if evidence['line']:
                line,_=_common_affine(evidence['value'],evidence['derivative'],point,public.variance_bounds)
                lines.append(line)
                tangent_upper,argmax=affine_envelope_maximum(lines,public.variance_bounds)
                upper=min(upper,tangent_upper)
            else: argmax=None
            if lower is not None:
                if upper<lower: raise ArithmeticError('Common upper bound lies below a common feasible value')
                if upper-lower<=optimization_tolerance: break
        converged=lower is not None and upper-lower<=optimization_tolerance
        up=math.ceil(upper/quantum);low=None if lower is None else math.floor(lower/quantum)
        result['upper_risk_grid'].append(up);result['lower_risk_grid'].append(low)
        result['per_design_gap_grid'].append(None if low is None else up-low)
        result['optimization_converged'].append(converged)
        result['evaluations_per_design'].append(len(points));result['tangent_counts_per_design'].append(len(lines))
        result['proposal_variance_hex'].append(float(proposal).hex())
        if F.from_float(float(proposal))!=proposal:
            result['proposal_variance_exact_overrides'][str(key)]=str(proposal)
        result['additional_variance_points_exact'].append([str(x) for x in points[1:]])
        branches[evidence['branch']]=branches.get(evidence['branch'],0)+1
        if lower is not None: maximum_gap=max(maximum_gap,upper-lower)
        else: result['missing_finite_lower_count']+=1
        if not converged: result['nonconverged_design_count']+=1
        if up<=0: accepted.append(key)
        elif lower is None or lower<=0: result['ambiguous_numeric_designs_abstained']+=1
    hv,keys=optimal_hypervolume(public.objectives,accepted,public.capacity)
    if accepted and not keys: keys=(accepted[0],)
    result.update(accepted_keys=accepted,recommended_keys=list(keys),hypervolume_exact=str(hv),
        support_branch_counts=branches,point_evaluation_branch_counts=point_branches,
        support_branch_counts_scope='last reliable evaluation state per design; point_evaluation_branch_counts counts every bounded point evaluation',
        max_unrounded_gap_exact=str(maximum_gap) if result['missing_finite_lower_count']==0 else None,
        status='complete_risk_bounds' if result['nonconverged_design_count']==0 else 'valid_risk_bounds_with_unmet_optimization_precision',
        upper_risk_grid_status='full_domain')
    return result


def recommend(public,stats,design,calibration,**kwargs):
    if not isinstance(stats,RegressionStatistics) or stats.public is not public:
        raise ValueError('Statistics and public model must agree')
    return recommend_from_snapshot(public,stats.snapshot(design),design,calibration,**kwargs)


__all__=['recommend_from_snapshot','recommend','lr_radius','affine_envelope_maximum',
         'DEFAULT_OPTIMIZATION_TOLERANCE','DEFAULT_MAX_EVALUATIONS']
