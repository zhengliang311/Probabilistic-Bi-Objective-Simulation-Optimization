from fractions import Fraction as F
import pytest

from research_v3.certified_numeric import Interval
from research_v3.radial_quantile_numeric import BudgetExceeded
from research_v3.radial_quantile_control import (
    decision,quantile_bracket,prepare_calibration,invert_radial,PreparationIncomplete)


class FakeEngine:
    def __init__(self,allowance=10**9):self.requests=0;self.allowance=allowance
    def counts(self):return {'point_attempts':self.requests}
    def check_budget(self,operation):
        if self.requests>=self.allowance:raise BudgetExceeded('point_budget_exhausted',{'operation':operation})
    def cdf_point(self,x):
        self.check_budget('fake_point');self.requests+=1
        return Interval.point(min(F(x)/10000,F(1)))
    def chi_square6_cdf(self,x):return Interval.point(min(F(x)/20,F(1)))
    def sf_interval(self,x):return 1-self.cdf_point(x)


def initial(upper=4):
    return dict(lower_exact='0',upper_exact=str(upper),lower_cdf_interval=['0','1/2'],
        upper_cdf_interval=['99/100','1'],lower_source={'kind':'test'},upper_source={'kind':'test'})


class FakePartition:
    def __init__(self,geometry,c,*,engine,radius):
        self.engine=engine;self.c=c;self.n=1
        self.intervals=geometry['intervals'];self.fail=geometry.get('fail')
    def summary(self):
        bounds=self.intervals[min(self.n-1,len(self.intervals)-1)]
        return dict(leaf_count=self.n,step_count=self.n-1,
            probability_bounds=[list(bounds)],inside_probability_bounds=[list(bounds)],
            tail_mass_upper_exact='0',maximum_inside_width_exact=str(F(bounds[1])-F(bounds[0])))
    def step(self):
        if self.fail=='budget':raise BudgetExceeded('point_budget_exhausted',{'completed_child':'paid but uncommitted'})
        if self.fail=='arithmetic':
            error=ArithmeticError('injected invalid child');error.partial_record={'paid_terms':3};raise error
        self.n+=1
        return {'step_index':self.n-1}


@pytest.mark.parametrize('bounds,expected',[
    (['0','19/20'],'undetermined'),(['19/20','1'],'at_or_above_target'),
    (['9/10','949/1000'],'below_target')])
def test_strict_lower_and_inclusive_upper(bounds,expected):assert decision(bounds)==expected


def test_prepare_event_bound_is_analytic_and_uses_outward_roots():
    record={};engine=FakeEngine()
    bracket=prepare_calibration({'k_max_interval':['2','3']},engine,record)
    assert record['status']=='completed' and record['valid_upper_bound_preserved']
    assert bracket['upper_cdf_interval']==['1521/1600','1']
    assert F(record['c0_exact'])>=F(record['c0_unrounded_exact'])
    assert F(record['c0_exact'])-F(record['c0_unrounded_exact'])<F(1,10**12)
    assert F(record['r_scale_lower_exact'])**2<=F(record['quantile_records'][1]['lower_exact'])/3119
    assert F(record['b_radius_upper_exact'])**2>=F(record['quantile_records'][0]['upper_exact'])
    assert decision(bracket['lower_cdf_interval'])=='below_target'


def test_quantile_initial_undetermined_stops_without_doubling():
    records=[];engine=FakeEngine()
    with pytest.raises(PreparationIncomplete,match='undetermined'):
        quantile_bracket(lambda x:Interval(Interval.point(0).lo,Interval.point(1).hi),
                         F(3,4),'fake',engine,records)
    assert len(records[0]['trace'])==1 and records[0]['upper_exact']=='1'
    assert not records[0]['upper_verified']


def test_budget_before_doubled_candidate_has_no_stale_upper_cdf():
    records=[];engine=FakeEngine(allowance=1)
    with pytest.raises(BudgetExceeded):quantile_bracket(engine.cdf_point,F(3,4),'fake',engine,records)
    saved=records[0]
    assert saved['lower_exact']=='1' and saved['upper_exact']=='2'
    assert saved['upper_cdf_interval'] is None and saved['upper_cdf_argument_exact'] is None
    assert F(saved['lower_cdf_interval'][1])==F(1,10000)


def test_sixteen_halvings_are_not_automatically_precision_success():
    result,objects=invert_radial({'intervals':[['19/20','1']]},FakeEngine(),initial(2048),
        started=0,clock=lambda:0,partition_factory=FakePartition)
    assert result['successful_bisections']==16 and len(objects)==16
    assert result['stop_reason']=='successful_bisection_limit'
    assert F(result['critical_bracket_width_exact'])==F(1,32)
    assert not result['radial_critical_precision_met']


def test_critical_precision_and_cross_query_leaf_accounting():
    result,objects=invert_radial({'intervals':[['0','1'],['19/20','1']]},FakeEngine(),initial(),
        started=0,clock=lambda:0,partition_factory=FakePartition)
    assert result['radial_critical_precision_met'] and result['successful_bisections']==9
    assert result['cumulative_leaf_count']==18==sum(p.n for p in objects)
    assert all(len(q['decision_trace'])==2 for q in result['query_records'])


def test_undetermined_query_uses_cumulative_leaf_limit_without_moving_upper():
    result,_=invert_radial({'intervals':[['0','1']]},FakeEngine(),initial(),
        started=0,clock=lambda:0,partition_factory=FakePartition,cumulative_leaves=3)
    assert result['stop_reason']=='cumulative_leaf_budget_exhausted'
    assert result['final_bracket']==initial() and result['cumulative_leaf_count']==3


@pytest.mark.parametrize('failure,status,reason',[
    ('budget','completed','point_budget_exhausted'),('arithmetic','failed_preserved','numerical_failure')])
def test_half_split_failure_retains_parent_and_valid_upper(failure,status,reason):
    result,objects=invert_radial({'intervals':[['0','1']],'fail':failure},FakeEngine(),initial(),
        started=0,clock=lambda:0,partition_factory=FakePartition)
    assert result['status']==status and result['stop_reason']==reason
    assert result['final_bracket']==initial() and result['cumulative_leaf_count']==1
    assert result['query_records'][0]['partial_record'] and objects[0].n==1


def test_root_resource_failure_retains_explicit_absent_partition():
    def fail(*args,**kwargs):raise BudgetExceeded('point_budget_exhausted',{'phase':'root'})
    result,objects=invert_radial({},FakeEngine(),initial(),started=0,clock=lambda:0,partition_factory=fail)
    assert result['status']=='completed' and result['query_count']==1 and objects==[None]
    assert result['cumulative_leaf_count']==0 and result['final_bracket']==initial()
    assert result['query_records'][0]['partial_record']=={'phase':'root'}
