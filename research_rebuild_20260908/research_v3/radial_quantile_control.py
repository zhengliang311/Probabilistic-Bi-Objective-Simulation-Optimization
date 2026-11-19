"""Preparation and reliable inversion of the conservative radial CDF only."""
from copy import deepcopy
from fractions import Fraction as F
import time

from .certified_numeric import Interval
from .radial_quantile_numeric import BudgetExceeded, RadialCDFPartition

TARGET=F(19,20)
QUANTILE_WIDTH=F(1,10**10)
CRITICAL_WIDTH=F(1,100)


def pair(value):
    if isinstance(value,Interval):
        value=(F(value.lo),F(value.hi))
    if not isinstance(value,(tuple,list)) or len(value)!=2:
        raise ValueError('Require a complete probability interval')
    if any(isinstance(v,(float,bool)) for v in value):
        raise TypeError('Probability endpoints must be exact')
    lower,upper=map(F,value)
    if not 0<=lower<=upper<=1:
        raise ArithmeticError('Invalid probability interval')
    return lower,upper


def decision(interval):
    lower,upper=pair(interval)
    if upper<TARGET:return 'below_target'
    if lower>=TARGET:return 'at_or_above_target'
    return 'undetermined'


class PreparationIncomplete(Exception):
    def __init__(self,reason):
        super().__init__(reason)
        self.reason=reason


def quantile_bracket(cdf,target,name,engine,record):
    """Bound a quantile with exact midpoint choices; never guess a crossing."""
    target=F(target)
    if not 0<target<1:raise ValueError('Target quantile must be interior')
    lower,upper=F(0),F(1)
    lower_cdf=(F(0),F(0))
    entry=dict(name=name,target_exact=str(target),width_target_exact=str(QUANTILE_WIDTH),
        maximum_expansions=32,maximum_bisections=96,trace=[],status='preparing',
        upper_cdf_interval=None,upper_cdf_argument_exact=None,upper_verified=False)
    record.append(entry)
    def snapshot():
        entry.update(lower_exact=str(lower),upper_exact=str(upper),lower_cdf_interval=list(map(str,lower_cdf)))
    def evaluate(x,operation):
        engine.check_budget(operation)
        attempted=dict(argument_exact=str(x),operation=operation,counts_before=deepcopy(engine.counts()))
        entry['trace'].append(attempted)
        value=pair(cdf(x))
        attempted.update(cdf_interval=list(map(str,value)),counts_after=deepcopy(engine.counts()))
        return value
    snapshot()
    for expansion in range(33):
        upper_cdf=evaluate(upper,'quantile_upper_'+name)
        entry['upper_cdf_interval']=list(map(str,upper_cdf))
        entry['upper_cdf_argument_exact']=str(upper)
        entry['expansions_completed']=expansion
        if upper_cdf[0]>=target:
            entry['upper_verified']=True
            break
        if upper_cdf[1]<=target:
            lower,lower_cdf=upper,upper_cdf
        else:
            entry['status']='undetermined';snapshot()
            raise PreparationIncomplete('quantile_comparison_undetermined')
        if expansion==32:
            entry['status']='upper_not_proved';snapshot()
            raise PreparationIncomplete('quantile_expansion_limit')
        upper*=2
        entry.update(upper_cdf_interval=None,upper_cdf_argument_exact=None)
        snapshot()
    for iteration in range(96):
        snapshot()
        if upper-lower<=QUANTILE_WIDTH:break
        midpoint=(lower+upper)/2
        interval=evaluate(midpoint,'quantile_midpoint_'+name)
        if interval[0]>=target:
            upper,upper_cdf=midpoint,interval
            action='move_upper'
        elif interval[1]<=target:
            lower,lower_cdf=midpoint,interval
            action='move_lower'
        else:
            entry['status']='undetermined';snapshot()
            raise PreparationIncomplete('quantile_comparison_undetermined')
        entry['trace'][-1].update(action=action,bracket_after_exact=[str(lower),str(upper)])
        entry['bisections_completed']=iteration+1
        entry['upper_cdf_interval']=list(map(str,upper_cdf))
        entry['upper_cdf_argument_exact']=str(upper)
    snapshot()
    if upper-lower>QUANTILE_WIDTH:
        entry['status']='precision_unmet'
        raise PreparationIncomplete('quantile_bisection_limit')
    if not lower_cdf[1]<=target<=upper_cdf[0]:
        raise ArithmeticError('Invalid prepared quantile bracket')
    entry.update(status='completed',width_exact=str(upper-lower),upper_cdf_interval=list(map(str,upper_cdf)))
    return entry


def prepare_calibration(geometry,engine,record):
    """Populate record incrementally so failed preparation retains its evidence."""
    record.update(status='preparing',quantile_records=[],valid_upper_bound_preserved=False)
    hq=quantile_bracket(engine.chi_square6_cdf,F(39,40),'chi_square_6',engine,record['quantile_records'])
    q=quantile_bracket(engine.cdf_point,F(1,40),'chi_square_3119',engine,record['quantile_records'])
    engine.check_budget('conservative_constant_roots')
    h_bound=Interval.point(F(hq['upper_exact'])).sqrt()
    r_bound=(Interval.point(F(q['lower_exact']))/3119).sqrt()
    b,r0=F(h_bound.hi),min(F(1),F(r_bound.lo))
    kmax=F(geometry['k_max_interval'][1])
    if not b>0 or not 0<r0<=1 or kmax<=0:
        raise ArithmeticError('Positive radial event constants were not proved')
    raw=b/r0+kmax*(1/r0-1)
    scaled=raw*10**12
    c0=F(-(-scaled.numerator//scaled.denominator),10**12)
    record.update(b_radius_upper_exact=str(b),r_scale_lower_exact=str(r0),
        b_root_interval=[str(h_bound.lo),str(h_bound.hi)],r_root_interval=[str(r_bound.lo),str(r_bound.hi)],
        k_max_upper_exact=str(kmax),c0_unrounded_exact=str(raw),c0_exact=str(c0),
        c0_cdf_evidence=dict(kind='independent_radial_and_scale_events',event_lower_exact='39/40',
                           probability_interval=['1521/1600','1']),
        valid_upper_bound_preserved=True)
    zero_sf=pair(engine.sf_interval(F(3119)))
    record['cdf_upper_bound_at_zero']=list(map(str,(F(0),zero_sf[1])))
    if zero_sf[1]>=TARGET:
        raise PreparationIncomplete('initial_radial_lower_endpoint_unproved')
    initial=dict(lower_exact='0',upper_exact=str(c0),lower_cdf_interval=['0',str(zero_sf[1])],
        upper_cdf_interval=['1521/1600','1'],
        lower_source=dict(kind='radial_zero_bounded_by_sf_at_degrees'),
        upper_source=dict(kind='independent_radial_and_scale_events'))
    record.update(status='completed',initial_bracket=initial,counts_at_end=deepcopy(engine.counts()))
    return initial


def partition_summary(partition):
    s=deepcopy(partition.summary())
    if type(s['leaf_count']) is not int or s['leaf_count']<1 or s['step_count']!=s['leaf_count']-1:
        raise ArithmeticError('Invalid retained binary partition counts')
    if len(s['probability_bounds'])!=1 or len(s['inside_probability_bounds'])!=1:
        raise ArithmeticError('Require a single radial CDF per query')
    inside=pair(s['inside_probability_bounds'][0]);full=pair(s['probability_bounds'][0])
    tail=F(s['tail_mass_upper_exact'])
    if not 0<=tail<=1 or full!=(inside[0],min(F(1),inside[1]+tail)):
        raise ArithmeticError('Radial CDF must include exactly one upper tail')
    return s


def invert_radial(geometry,engine,initial,*,started,clock=time.perf_counter,
                  cumulative_leaves=65536,max_bisections=16,partition_factory=RadialCDFPartition):
    """Retain valid radial endpoints even when an atomic update cannot finish."""
    if type(cumulative_leaves) is not int or cumulative_leaves<1 or type(max_bisections) is not int or not 0<=max_bisections<=16:
        raise ValueError('Invalid finite radial inversion limits')
    bracket=deepcopy(initial)
    if not 0<=F(bracket['lower_exact'])<F(bracket['upper_exact']) or decision(bracket['lower_cdf_interval'])!='below_target' or decision(bracket['upper_cdf_interval'])!='at_or_above_target':
        raise ValueError('Initial radial CDF endpoints must prove both sides')
    queries,objects=[],[]
    successes=leaves=0
    start_counts=deepcopy(engine.counts())
    def elapsed():return clock()-started
    def finish(reason, failure=None):
        width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
        return dict(status='failed_preserved' if failure else 'completed',stop_reason=reason,
            initial_bracket=deepcopy(initial),final_bracket=deepcopy(bracket),
            critical_bracket_width_exact=str(width),critical_width_target_exact='1/100',
            radial_critical_precision_met=width<=CRITICAL_WIDTH,valid_upper_bound_preserved=True,
            successful_bisections=successes,maximum_successful_bisections=max_bisections,
            cumulative_leaf_count=leaves,cumulative_leaf_limit=cumulative_leaves,
            query_count=len(queries),query_records=queries,compute_seconds=elapsed(),
            counts_before_inversion=start_counts,counts_at_end=deepcopy(engine.counts()),
            failure=failure,simulation_evaluation_budget_used=0,
            scope='Brackets c_rad*, not the finite-direction optimum c_true*. Its upper endpoint is sufficient for simultaneous coverage.'),objects
    while True:
        width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
        if width<=CRITICAL_WIDTH:return finish('radial_critical_precision_met')
        if successes>=max_bisections:return finish('successful_bisection_limit')
        if leaves>=cumulative_leaves:return finish('cumulative_leaf_budget_exhausted')
        try:engine.check_budget('new_query')
        except BudgetExceeded as exc:return finish(exc.reason)
        midpoint=(F(bracket['lower_exact'])+F(bracket['upper_exact']))/2
        query=dict(query_id=len(queries),critical_exact=str(midpoint),bracket_before=deepcopy(bracket),
            bracket_after=deepcopy(bracket),status='initializing',initial_summary=None,final_summary=None,
            decision='undetermined',decision_trace=[],timed_split_trace=[],
            started_seconds=elapsed(),counts_before=deepcopy(engine.counts()),
            cumulative_leaf_count_before_root=leaves,partial_record=None)
        queries.append(query);objects.append(None)
        closed=leaves
        partition=None
        try:
            partition=partition_factory(geometry,midpoint,engine=engine,radius=F(8))
            objects[-1]=partition
            s=partition_summary(partition)
            if s['leaf_count']!=1:raise ArithmeticError('One new root must consume exactly one leaf')
            leaves=closed+1
            query.update(initial_summary=deepcopy(s),root_completed_seconds=elapsed(),status='refining')
            while True:
                query['final_summary']=deepcopy(s)
                full=s['probability_bounds'][0]
                sign=decision(full)
                query.update(decision=sign,decision_cdf_interval=list(map(str,pair(full))))
                query['decision_trace'].append(dict(after_successful_splits=s['step_count'],
                    cdf_interval=list(map(str,pair(full))),decision=sign,
                    cumulative_leaf_count=leaves,observed_at_seconds=elapsed(),
                    counts=deepcopy(engine.counts())))
                if sign!='undetermined':
                    endpoint='lower' if sign=='below_target' else 'upper'
                    bracket[endpoint+'_exact']=str(midpoint)
                    bracket[endpoint+'_cdf_interval']=list(map(str,pair(full)))
                    bracket[endpoint+'_source']=dict(kind='radial_query',query_id=query['query_id'])
                    successes+=1
                    query.update(status='decided',bracket_after=deepcopy(bracket),
                        terminal_seconds=elapsed(),cumulative_leaf_count_at_end=leaves,
                        counts_at_end=deepcopy(engine.counts()))
                    break
                if leaves>=cumulative_leaves:
                    query.update(status='undetermined_resource_exit',terminal_seconds=elapsed(),
                        cumulative_leaf_count_at_end=leaves,counts_at_end=deepcopy(engine.counts()))
                    return finish('cumulative_leaf_budget_exhausted')
                engine.check_budget('partition_split')
                before=elapsed();count_before=deepcopy(engine.counts())
                split=partition.step()
                after=elapsed();updated=partition_summary(partition)
                previous=pair(s['probability_bounds'][0]);current=pair(updated['probability_bounds'][0])
                if updated['leaf_count']!=s['leaf_count']+1 or not previous[0]<=current[0]<=current[1]<=previous[1]:
                    raise ArithmeticError('Committed radial split must refine the prior full CDF')
                leaves=closed+updated['leaf_count']
                query['timed_split_trace'].append(dict(before_seconds=before,after_seconds=after,
                    counts_before=count_before,counts_after=deepcopy(engine.counts()),split=split,
                    cumulative_leaf_count_after=leaves,probability_bounds_after=deepcopy(updated['probability_bounds'])))
                s=updated
        except Exception as exc:
            # Budget is a normal incomplete query; arithmetic failures stay failures.
            query.update(status='undetermined_resource_exit' if isinstance(exc,BudgetExceeded) else 'failed_preserved',
                terminal_seconds=elapsed(),cumulative_leaf_count_at_end=leaves,
                counts_at_end=deepcopy(engine.counts()),partial_record=deepcopy(getattr(exc,'partial_record',None)),
                exception_type=type(exc).__name__,exception_message=str(exc))
            if partition is not None:
                try:
                    retained=partition_summary(partition)
                    query['final_summary']=retained
                    leaves=closed+retained['leaf_count']
                    query['cumulative_leaf_count_at_end']=leaves
                except Exception as summary_error:
                    query['summary_validation_failure']=dict(exception_type=type(summary_error).__name__,
                        message=str(summary_error),partial_record=getattr(summary_error,'partial_record',None))
            if isinstance(exc,BudgetExceeded):return finish(exc.reason)
            failure=dict(exception_type=type(exc).__name__,message=str(exc),query_id=query['query_id'],
                         partial_record=deepcopy(getattr(exc,'partial_record',None)))
            return finish('numerical_failure',failure)
