"""Synthetic arithmetic and data-contract tests; no formal inputs or RNG."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as F
from itertools import combinations

import pytest

from research_v3 import acceptance_gap_diagnostic as diagnostic
from research_v3.certified_numeric import Interval


@pytest.mark.parametrize('lo,hi,expected', [(-3,-1,'accepted'), (-1,0,'accepted'),
    (None,0,'accepted'), (1,2,'positive_lower'), (0,2,'cross_zero'),
    (-1,2,'cross_zero'), (None,2,'missing_lower'), (None,None,'missing_lower')])
def test_exact_risk_classes(lo,hi,expected):
    result=diagnostic.classify_risk(lo,hi,F(1,10**12))
    assert result['risk_classification']==expected
    assert result['qL_exact']==(None if lo is None else str(F(lo,10**12)))


@pytest.mark.parametrize('lo,hi,q', [(2,1,1),(1,None,1),(0,1,0),(0,True,1),(0,1.,1)])
def test_malformed_or_float_grids_rejected(lo,hi,q):
    with pytest.raises((ValueError,TypeError)):
        diagnostic.classify_risk(lo,hi,q)


def test_hypervolume_matches_independent_vertical_strip_area_and_keeps_full_unsafe_area():
    points=[(F(1,10),F(7,10)),(F(2,5),F(2,5)),(F(7,10),F(1,10)),(0,0)]
    for n in range(4):
        for keys in combinations(range(4),n):
            ordered=sorted(points[k] for k in keys)
            area=F(0);last_y=F(1)
            for x,y in ordered:
                if y<last_y:area+=(1-x)*(last_y-y);last_y=y
            assert diagnostic.exact_hypervolume(points,keys)==area
    assert diagnostic.exact_hypervolume(points,[3])>diagnostic.exact_hypervolume(points,[0,1,2])
    with pytest.raises(ValueError):diagnostic.exact_hypervolume(points,[0,0])


def point_record(mu='0',critical='1',bounds=('-2','2'),phi=(1,1,0,0,0,0),estimate_interval=None):
    inverse=tuple(tuple(F(i==j) for j in range(6)) for i in range(6))
    h=sum(F(x)**2 for x in phi);w=F(phi[0]);geometry=(h,w,h-1,h-w*w)
    estimates=(Interval.point(mu) if estimate_interval is None else diagnostic._interval(estimate_interval),
               *(Interval.point(0) for _ in range(5)))
    return diagnostic._point_record(tuple(map(F,phi)),geometry,inverse,estimates,Interval.point(60),F(critical),60,
        F(1,10),F(0),tuple(map(F,bounds)),F(1),'synthetic_saved_coordinate',(F(0),)*6,F(1),
        diagnostic._interval([F(1281551565544,10**12),diagnostic.Z_PLUS]))


def test_fixed_point_interior_support_and_same_point_signed_identity():
    record=point_record()
    assert record['common_feasible'] and record['status']=='support_reconstructed'
    assert record['branch']=='unrestricted_slab_support'
    lo,hi=map(F,record['support_interval'])
    assert lo*lo<=2<=hi*hi
    components=record['signed_components'].values()
    lo_sum=sum((F(c[0]) for c in components),F(0));hi_sum=sum((F(c[1]) for c in components),F(0))
    actual_lo,actual_hi=map(F,record['total_excess_over_true_quantile_interval'])
    assert max(lo_sum,actual_lo)<=min(hi_sum,actual_hi)


def test_clipped_face_expansion_can_be_negative():
    record=point_record(mu='2',critical='2',bounds=('-1','1'),phi=(1,0,0,0,0,0))
    assert record['status']=='support_reconstructed' and record['branch']=='upper_slab_face'
    lo,hi=map(F,record['support_interval']);assert lo<=1<=hi
    assert F(record['signed_components']['support_expansion_interval'][1])<0


def test_uncertain_support_branch_keeps_projection_without_claiming_support():
    record=point_record(bounds=('-1','1'),estimate_interval=['.29','.30'])
    assert record['common_feasible'] and record['status']=='support_branch_undetermined'
    assert record['support_interval'] is record['total_interval'] is None
    assert record['feasible_projection_value_interval'] is not None
    assert record['common_feasible_lower_exact'] is not None


def test_full_statistic_box_common_feasibility_not_midpoint_membership():
    record=point_record(bounds=('-1','1'),estimate_interval=['0','3'])
    assert record['common_feasible'] is False
    assert record['common_feasible_lower_exact'] is record['feasible_projection_value_interval'] is None


def test_zero_radius_is_a_feasible_point_not_missing_zero_imputation():
    record=point_record(critical='0',phi=(1,0,0,0,0,0))
    assert record['common_feasible'] and record['common_feasible_lower_exact'] is not None
    assert F(record['radius_interval'][0])==F(record['radius_interval'][1])==0


def test_exact_override_precedes_nonbinary_hex_and_preserves_original_order():
    rec={'proposal_variance_hex':[float(F(8,5)).hex()], 'proposal_variance_exact_overrides':{'0':'8/5'},
         'additional_variance_points_exact':[['3/2']], 'evaluations_per_design':[2]}
    values=diagnostic.saved_variance_points(rec,0,['1/2','8/5'])
    assert values==[(F(8,5),'proposal_variance_exact_override'),(F(3,2),'additional_variance_point_exact')]
    del rec['proposal_variance_exact_overrides']['0']
    with pytest.raises(ValueError,match='escaped'):diagnostic.saved_variance_points(rec,0,['1/2','8/5'])


def synthetic_bundle():
    features=[[1,int(k==0),int(k==1),int(k==2),int(k==3),0] for k in range(4)]
    public={'features':features,'scales':['1/10']*4,'offsets':['0']*4,
            'objectives':[['1/10','7/10'],['2/5','2/5'],['7/10','1/10'],['0','0']],
            'intercept_bounds':['-3','3'],'variance_bounds':['1/2','8/5'],
            'capacity':3,'reference':['1','1'],'public_identity':'synthetic_public'}
    inverse=[[str(F(i==j,100)) for j in range(6)] for i in range(6)]
    prepared={'public_identity':'synthetic_public','prepared_identity':'synthetic_prepared','sample_size':60,
              'regression_rank':6,'inverse_precision_exact':inverse,
              'design_geometry_exact':[['1/50','1/100','1/100','1/100']]*4}
    hv=diagnostic.exact_hypervolume(public['objectives'],[0,1,2])
    geometry={'world_index':0,'theta':'-3/2','variance':'1','z_interval':['160193945693/125000000000','256310313109/200000000000'],
              'optimum_lower_exact':str(hv),'optimum_upper_exact':str(hv),'uncertain_keys':[],
              'feasible_keys':[0,1,2],'possibly_feasible_keys':[0,1,2],
              'margin_restricted_optima':[{'additional_quantile_margin':'1/20','optimizer_keys':[0,1,2],
                                          'uncertain_count':0,'optimum_lower_exact':str(hv),'optimum_upper_exact':str(hv)}]}
    witness=diagnostic.validate_witness(public,geometry,[0,1,2],true_beta_exact=['-2',0,0,0,0,0])
    rec={'world_index':0,'replication':0,'method':diagnostic.METHODS[0],'budget':60,'regression_rank':6,'degrees':54,
         'public_identity':'synthetic_public','prepared_identity':'synthetic_prepared',
         'coefficient_estimate_intervals':[['-2','-2']]+[['0','0']]*5,'sse_interval':['60','60'],
         'critical_upper_exact':'15','upper_risk_grid':[-2]*4,'lower_risk_grid':[-3]*4,'per_design_gap_grid':[1]*4,
         'optimization_converged':[True]*4,'evaluations_per_design':[1]*4,'proposal_variance_hex':[float(1).hex()]*4,
         'proposal_variance_exact_overrides':{},'additional_variance_points_exact':[[] for _ in range(4)],
         'accepted_keys':[0,1,2,3],'recommended_keys':[3],'hypervolume_exact':'1','empty_parameter_intersection':False,
         'numerical_abstention':False,'risk_quantum_exact':'1/1000000000000',
         'optimization_tolerance_exact':'1/100000000','max_evaluations_per_design':12}
    evaluation={k:rec[k] for k in ['world_index','replication','method','budget']}
    evaluation.update(unsafe=True,empty=False,feasible_hypervolume_exact='0',relative_hypervolume_exact='0',
                      safe_quality_success={rho:False for rho in diagnostic.RHOS})
    return public,prepared,rec,evaluation,witness,geometry


def test_validate_witness_retains_response_unit_margin_and_rejects_changed_keys_or_truth():
    public,_,_,_,witness,geometry=synthetic_bundle()
    assert witness['margin_exact']=='1/20' and F(witness['witness_relative_hv_exact'])==1
    with pytest.raises(ValueError,match='predeclared'):diagnostic.validate_witness(public,geometry,[1,0,2],true_beta_exact=['-2',0,0,0,0,0])
    with pytest.raises(ValueError,match='margin'):diagnostic.validate_witness(public,geometry,[0,1,2],true_beta_exact=['0',0,0,0,0,0])


def test_all_witness_accepted_compares_full_hv_not_unsafe_feasible_part():
    public,prepared,rec,evaluation,witness,_=synthetic_bundle()
    output=diagnostic.diagnose_recommendation(public,prepared,rec,evaluation,witness)
    portfolio=output['portfolio_record']
    assert portfolio['all_witness_accepted'] and portfolio['unsafe']
    assert portfolio['full_hv_dominates_witness'] and not portfolio['optimizer_consistency_violation']
    assert F(portfolio['recommended_full_hv_ratio_exact'])>1 and portfolio['recommended_feasible_hv_exact']=='0'
    assert len(output['design_rows'])==3 and portfolio['new_fixed_point_arithmetic_evaluations']==3


def test_positive_grid_lower_with_global_physical_correction_remains_positive():
    public,prepared,rec,evaluation,witness,_=synthetic_bundle()
    rec['lower_risk_grid']=[1]*4;rec['upper_risk_grid']=[2]*4;rec['accepted_keys']=rec['recommended_keys']=[];rec['hypervolume_exact']='0'
    evaluation.update(unsafe=False,empty=True)
    output=diagnostic.diagnose_recommendation(public,prepared,rec,evaluation,witness,point_reconstruction=False)
    for row in output['design_rows']:
        correction=F(row['physical_quantile_correction_upper_exact'])
        assert correction>F(1,10**13)  # Uses sqrt(vmax)>sqrt(true v), not true variance.
        assert F(row['physical_adjusted_lower_exact'])>0 and row['physical_region_blocked']
        assert row['point_records'][0]['status']=='reconstruction_not_requested'


def test_missing_saved_lower_stays_unknown_even_with_a_new_fixed_point_lower():
    public,prepared,rec,evaluation,witness,_=synthetic_bundle()
    rec['lower_risk_grid']=[None]*4;rec['upper_risk_grid']=[1]*4;rec['per_design_gap_grid']=[None]*4
    rec['accepted_keys']=rec['recommended_keys']=[];rec['hypervolume_exact']='0';evaluation.update(unsafe=False,empty=True)
    out=diagnostic.diagnose_recommendation(public,prepared,rec,evaluation,witness)
    assert all(r['risk_classification']=='missing_lower' and r['qL_exact'] is None for r in out['design_rows'])
    assert all(r['maximum_reconstructed_point_lower_exact'] is not None for r in out['design_rows'])


def test_optimizer_violation_is_recorded_without_replacing_original_recommendation():
    public,prepared,rec,evaluation,witness,_=synthetic_bundle()
    rec['recommended_keys']=[0];hv=diagnostic.exact_hypervolume(public['objectives'],[0]);rec['hypervolume_exact']=str(hv)
    evaluation.update(unsafe=False,feasible_hypervolume_exact=str(hv),relative_hypervolume_exact=str(hv/F(witness['h0_exact'])),
                      safe_quality_success={rho:hv>=F(rho)*F(witness['h0_exact']) for rho in diagnostic.RHOS})
    result=diagnostic.diagnose_recommendation(public,prepared,rec,evaluation,witness,point_reconstruction=False)
    assert result['portfolio_record']['optimizer_consistency_violation']
    assert result['portfolio_record']['recommended_keys']==[0]


def test_whole_record_abstention_has_three_missing_checks_not_vacuous_acceptance():
    public,prepared,rec,evaluation,witness,_=synthetic_bundle()
    rec.update(numerical_abstention=True,upper_risk_grid=[],lower_risk_grid=[],accepted_keys=[],recommended_keys=[],hypervolume_exact='0',sse_interval=['0','0'])
    evaluation.update(unsafe=False,empty=True)
    result=diagnostic.diagnose_recommendation(public,prepared,rec,evaluation,witness)
    assert not result['portfolio_record']['all_witness_accepted']
    assert all(r['missing_reason']=='numerical_abstention' and r['qU_exact'] is None for r in result['design_rows'])


def test_summary_requires_complete_prespecified_identites_and_keeps_negative_outcomes():
    public,prepared,rec,evaluation,witness,_=synthetic_bundle()
    template=diagnostic.diagnose_recommendation(public,prepared,rec,evaluation,witness,point_reconstruction=False)
    portfolios=[];designs=[]
    for w in range(3):
        for rep in range(64):
            for method in diagnostic.METHODS:
                for n in diagnostic.BUDGETS:
                    identity=dict(world_index=w,replication=rep,method=method,budget=n)
                    portfolios.append(template['portfolio_record']|identity)
                    designs.extend(r|identity for r in template['design_rows'])
    summary=diagnostic.summarize_diagnostics(portfolios,designs)
    assert len(summary['cells'])==18 and summary['design_checks']==3456 and summary['original_unsafe_count']==1152
    assert summary['all_witness_accepted_count']==1152 and summary['optimizer_consistency_violations']==0
    with pytest.raises(ValueError):diagnostic.summarize_diagnostics(portfolios[:-1],designs)
    altered=list(designs);altered[-1]=altered[0]
    with pytest.raises(ValueError):diagnostic.summarize_diagnostics(portfolios,altered)
