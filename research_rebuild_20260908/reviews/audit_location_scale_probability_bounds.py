"""High-precision probability and rational combinatorial audit; zero draws."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from math import factorial
import hashlib
import json
import sys
import mpmath as mp

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from research_v3.certified_numeric import Interval, normal_cdf_interval


def mpr(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def area(points,keys):
    value=F(0)
    for n in range(1,len(keys)+1):
        for subset in combinations(keys,n):
            value+=(-1)**(n+1)*(1-max(points[k][0] for k in subset))*(1-max(points[k][1] for k in subset))
    return value


def best(catalog,eligible):
    possible=[(keys,value) for keys,value in catalog if all(k in eligible for k in keys)]
    highest=max(v for keys,v in possible)
    return highest,{keys for keys,v in possible if v==highest}


def main():
    mp.mp.dps=160
    folder=BASE/'outputs/location_scale_probability_bound_diagnostic'
    rows=json.loads((folder/'results.json').read_text(encoding='utf-8'))
    summary=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
    points=tuple((F(1,20)+F(3*i,28)+F(j,20),F(4,5)-F(3*i,28)+F(j,20)) for i in range(8) for j in range(4))
    offsets=tuple(-F(31,50)-F(13*j,300)+F(3*i,350) for i in range(8) for j in range(4))
    scales=tuple(F(53,100)-F(9*i,350)-F(2*j,75) for i in range(8) for j in range(4))
    catalog=[((),F(0))]
    for n in (1,2,3):catalog.extend((keys,area(points,keys)) for keys in combinations(range(32),n))
    cases=[];point_checks=[];maximum_width=F(0);maximum_gap=F(0)
    for row in rows:
        theta,v=F(row['theta']),F(row['variance_multiplier'])
        true_keys=set();tight_keys=set();old_keys=set();unresolved=[];widths=[];gaps=[]
        for k,(m,s) in enumerate(zip(offsets,scales)):
            margin=-m-theta
            truth=(1+mp.erf(mpr(margin)/mp.sqrt(2*mpr(v)*mpr(s)**2)))/2
            interval=normal_cdf_interval(Interval.point(margin)/(Interval.point(v).sqrt()*Interval.point(s)))
            lo,hi=F(interval.lo),F(interval.hi)
            assert mpr(lo)<=truth<=mpr(hi)
            w=margin**2/(2*v*s*s)
            old=F(0) if margin<0 else 1-F(1,2)/sum((w**j/F(factorial(j)) for j in range(33)),F(0))
            assert mpr(old)<=truth
            if truth>=mpr(F(9,10)):true_keys.add(k)
            if lo>=F(9,10):tight_keys.add(k)
            elif hi>=F(9,10):unresolved.append(k)
            if old>=F(9,10):old_keys.add(k)
            widths.append(hi-lo);gaps.append(lo-old)
            point_checks.append({'theta':str(theta),'variance_multiplier':str(v),'key':k,
                                 'reference_cdf_160_digits':mp.nstr(truth,160),
                                 'lower':str(lo),'upper':str(hi),'reference_contained':True})
        assert tight_keys==true_keys==set(row['tight_accepted_keys'])
        assert old_keys==set(row['old_accepted_keys']) and unresolved==row['numerically_unresolved_keys']
        old_value,old_optima=best(catalog,old_keys);true_value,true_optima=best(catalog,true_keys)
        assert true_value==F(row['tight_optimum']['hypervolume_exact'])
        assert old_value==F(row['old_optimum']['hypervolume_exact'])
        assert tuple(row['tight_optimum']['keys']) in true_optima
        assert tuple(row['old_optimum']['keys']) in old_optima
        assert float(max(widths))==row['maximum_CDF_interval_width']
        assert float(max(gaps))==row['maximum_tight_lower_minus_old_bound']
        maximum_width=max(maximum_width,max(widths));maximum_gap=max(maximum_gap,max(gaps))
        cases.append({'theta':str(theta),'variance_multiplier':str(v),
                      'true_eligible_count':len(true_keys),'old_eligible_count':len(old_keys),
                      'true_optimum':str(true_value),'old_optimum':str(old_value),
                      'relative_value':str(old_value/true_value),
                      'all_true_optima':[list(x) for x in sorted(true_optima)],
                      'all_old_optima':[list(x) for x in sorted(old_optima)]})
    mean_ratio=sum((F(c['relative_value']) for c in cases),F(0))/len(cases)
    assert abs(float(mean_ratio)-summary['mean_old_relative_optimal_hypervolume'])<1e-15
    assert float(maximum_width)==summary['maximum_CDF_interval_width']
    assert float(maximum_gap)==summary['maximum_tight_lower_minus_old_bound']
    assert summary['raw_trajectory_calls']==0
    result={'passed':True,'new_simulator_calls':0,'anchors_checked':len(cases),
            'probability_values_checked':len(point_checks),'mpmath_decimal_digits':160,
            'reference_cdf_outside_reported_interval':0,'unresolved_classifications':0,
            'mean_old_relative_optimal_hypervolume':float(mean_ratio),
            'mean_old_relative_optimal_hypervolume_exact':str(mean_ratio),
            'maximum_CDF_interval_width':float(maximum_width),
            'maximum_tight_lower_minus_old_bound':float(maximum_gap),
            'method':'Rebuilt public offsets, scales and objectives; mpmath erf reference; direct exact 32-degree positive exponential sum for the old bound; full subset enumeration and rational rectangle inclusion-exclusion for both selected domains. Only the new interval function was imported to compare its endpoints against an independent high-precision reference.',
            'scope':'Known-parameter analytical tail-bound diagnostic. High-precision agreement is an independent numerical check, not a substitute for the directed-rounding proof or a learning/optimization performance experiment.',
            'input_sha256':hashlib.sha256((folder/'results.json').read_bytes()).hexdigest(),
            'cases':cases,'point_checks':point_checks}
    (BASE/'reviews/location_scale_probability_bounds_independent_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('point_checks','cases')},indent=2))


if __name__=='__main__':main()
