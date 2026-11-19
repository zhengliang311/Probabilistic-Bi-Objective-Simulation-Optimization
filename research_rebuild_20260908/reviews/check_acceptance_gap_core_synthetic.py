"""Bounded deterministic fixed-point check. No formal inputs, RNG, or search."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys
import mpmath as mp

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from research_v3.acceptance_gap_diagnostic import _point_record, _interval, Z_PLUS
from research_v3.certified_numeric import Interval

mp.mp.dps=100


def m(x):
    x=F(x)
    return mp.mpf(x.numerator)/x.denominator


def contained(interval,value):
    assert m(interval[0]) <= value <= m(interval[1]), (interval,mp.nstr(value,105))


def check(name,phi,estimate_bounds,sse_bounds,critical,bounds,correlated,expected_status,expected_branch):
    phi=tuple(map(F,phi))
    inverse=[[F(i==j) for j in range(6)] for i in range(6)]
    if correlated:
        inverse[0][1]=inverse[1][0]=F(-1,2)
    inverse=tuple(map(tuple,inverse))
    h=sum(phi[i]*inverse[i][j]*phi[j] for i in range(6) for j in range(6))
    w=sum(inverse[0][j]*phi[j] for j in range(6))
    c=inverse[0][0]
    hc=h-w*w/c
    geom=(h,w,h-2*w+c,hc)
    estimates=(_interval(estimate_bounds),*(Interval.point(0) for _ in range(5)))
    point=F(1);s=F(1,10);truth=(F(0),)*6;true_v=F(1)
    zlo=Z_PLUS-F(1,10**12)
    rec=_point_record(phi,geom,inverse,estimates,_interval(sse_bounds),F(critical),60,s,F(0),
                      tuple(map(F,bounds)),point,'synthetic_exact_variance',truth,true_v,_interval([zlo,Z_PLUS]))
    assert rec['status']==expected_status and rec['branch']==expected_branch,(name,rec)
    comparisons=0
    for mu in (F(estimate_bounds[0]),sum(map(F,estimate_bounds))/2,F(estimate_bounds[1])):
        for W in (F(sse_bounds[0]),sum(map(F,sse_bounds))/2,F(sse_bounds[1])):
            R=m(critical)+60-60*mp.log(mp.mpf(60)/m(W))-m(W)
            distance=max(F(0),F(bounds[0])-mu,mu-F(bounds[1]))
            is_feasible=R>=m(distance*distance/c)
            if rec['common_feasible']:
                assert is_feasible
                projected=min(F(bounds[1]),max(F(bounds[0]),mu))
                projection=m(phi[0]*mu+w/c*(projected-mu))+m(Z_PLUS*s)
                contained(rec['feasible_projection_value_interval'],projection)
                maximizing_intercept=m(mu)+m(w)*mp.sqrt(R/m(h))
                if m(bounds[0])<=maximizing_intercept<=m(bounds[1]):
                    support=m(phi[0]*mu)+mp.sqrt(m(h)*R)
                else:
                    e=F(bounds[1]) if maximizing_intercept>m(bounds[1]) else F(bounds[0])
                    support=m(phi[0]*mu+w/c*(e-mu))+mp.sqrt(m(hc)*(R-m((e-mu)**2/c)))
                total=support+m(Z_PLUS*s)
                assert m(rec['common_feasible_lower_exact'])<=total
                if rec['status']=='support_reconstructed':
                    contained(rec['support_interval'],support)
                    contained(rec['scale_interval'],m(Z_PLUS*s))
                    contained(rec['total_interval'],total)
                    parts=rec['signed_components']
                    contained(parts['estimation_error_interval'],m(phi[0]*mu))
                    contained(parts['support_expansion_interval'],support-m(phi[0]*mu))
                    contained(parts['variance_scale_shift_interval'],mp.mpf(0))
                    for z in (zlo,Z_PLUS):
                        contained(parts['quantile_bracket_correction_interval'],m((Z_PLUS-z)*s))
                        contained(rec['total_excess_over_true_quantile_interval'],total-m(z*s))
                else:
                    assert rec['support_interval'] is rec['total_interval'] is rec['signed_components'] is None
            else:
                assert rec['common_feasible_lower_exact'] is rec['feasible_projection_value_interval'] is None
            comparisons+=1
    return dict(case=name,status=rec['status'],branch=rec['branch'],statistic_members_checked=comparisons)


def main():
    out=BASE/'reviews/acceptance_gap_core_synthetic_check.json'
    assert not out.exists()
    cases=[
        ('negative_covariance_lower_face',(1,4,0,0,0,0),['0','0'],['60','60'],'1',['-1/10','1/5'],True,'support_reconstructed','lower_slab_face'),
        ('negative_face_expansion',(1,0,0,0,0,0),['2','2'],['60','60'],'2',['-1','1'],True,'support_reconstructed','upper_slab_face'),
        ('correlated_interior',(1,4,0,0,0,0),['-1/5','-1/5'],['60','60'],'1',['-1','1'],True,'support_reconstructed','unrestricted_slab_support'),
        ('branch_uncertain_projection',(1,1,0,0,0,0),['29/100','3/10'],['599/10','601/10'],'1',['-1','1'],False,'support_branch_undetermined','support_branch_unresolved'),
        ('midpoint_only_feasible_rejected',(1,1,0,0,0,0),['0','3'],['60','60'],'1',['-1','1'],False,'common_feasibility_undetermined',None),
        ('zero_radius_nonempty',(1,4,0,0,0,0),['0','0'],['60','60'],'0',['-1','1'],True,'support_reconstructed','unrestricted_slab_support'),
    ]
    result=[check(*c) for c in cases]
    files=['research_v3/acceptance_gap_diagnostic.py','research_v3/tests/test_acceptance_gap_diagnostic.py',
           'research_v3/regression_lr_information.py','research_v3/certified_numeric.py',
           'reviews/check_acceptance_gap_core_synthetic.py']
    report=dict(status='PASS',scope='Six deterministic fixed-coordinate fixtures; 100-digit independent scalar formulas against outward output. Finite checks supplement the analytic proof, do not replace it.',
                cases=result,total_statistic_members_checked=sum(r['statistic_members_checked'] for r in result),
                formal_inputs_read=0,new_simulator_calls=0,new_rng_calls=0,new_optimization_searches=0,new_recommendations=0,
                precision_decimal_digits=100,source_hashes={s:hashlib.sha256((BASE/s).read_bytes()).hexdigest() for s in files})
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','total_statistic_members_checked','formal_inputs_read')}))


if __name__=='__main__':main()
