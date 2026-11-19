"""Exact-log-series check of the full 32-design nonempty-probability obstruction."""
from fractions import Fraction as F
import json
from pathlib import Path

from audit_gaussian_information_capacity_outputs import reduced_log,binary_bounds


def check():
    scales=tuple(F(53,100)-F(9,50)*F(i,7)-F(2,25)*F(j,3)
                 for i in range(8) for j in range(4))
    source=(F(1,5),F(7,5))
    alternative=(F(3,10),F(8,5))
    means=tuple(-F(31,50)-F(13,100)*F(j,3)+F(3,50)*F(i,7)
                for i in range(8) for j in range(4))
    # Machin's identity and alternating atan terms give pi > 3.
    assert 16*(F(1,5)-F(1,5)**3/3)-4*F(1,239)>3
    assert F(126,100)**2<alternative[1] and F(2449,1000)**2<6
    probability_uppers=[]
    for mean,scale in zip(means,scales):
        margin=-mean-alternative[0]
        if margin<=0:
            probability_uppers.append(F(1,2))
        else:
            z=margin/(F(126,100)*scale)
            # exp(-u) <= 1-u+u^2/2; integrate at u=t^2/2.
            probability_uppers.append(F(1,2)+F(1000,2449)*(z-z**3/6+z**5/40))
    assert max(probability_uppers)<F(9,10)
    precision=sum((1/s**2 for s in scales),F(0))
    low,high=reduced_log(alternative[1]/source[1])
    constant=16*(source[1]/alternative[1]-1)+(source[0]-alternative[0])**2*precision/(2*alternative[1])
    kl=(16*low+constant,16*high+constant)
    required=binary_bounds(F(1,2),F(1,20))
    assert kl[1]<required[0]
    result={'budget':32,'source_parameter':list(map(str,source)),
        'alternative_parameter':list(map(str,alternative)),
        'top32_precision_sum_exact':str(precision),'gaussian_KL_capacity_interval':list(map(str,kl)),
        'binary_KL_half_vs_one_twentieth_interval':list(map(str,required)),
        'strict_positive_gap_lower_exact':str(required[0]-kl[1]),
        'KL_capacity_upper_float':float(kl[1]),'required_information_lower_float':float(required[0]),
        'gap_lower_float':float(required[0]-kl[1]),
        'all_design_probability_upper_exact':str(max(probability_uppers)),
        'all_design_probability_upper_float':float(max(probability_uppers)),
        'conclusion':'nonempty recommendation probability is strictly below one half at this source world for every common uniformly 5%-safe algorithm observing each of the 32 designs at most once',
        'all_designs_infeasible_at_alternative_independently_proved':True,
        'arithmetic_basis':'exact rational range-reduced logarithm series with analytic remainder',
        'production_math_imported':False,'new_simulator_calls':0}
    output=Path(__file__).with_name('gaussian_information_half_probability_check.json')
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:result[key] for key in ('KL_capacity_upper_float','required_information_lower_float','gap_lower_float','conclusion')},indent=2))


if __name__=='__main__':
    check()
