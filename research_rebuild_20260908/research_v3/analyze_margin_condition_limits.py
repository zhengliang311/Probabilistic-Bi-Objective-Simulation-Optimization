"""Evaluate three fixed probability ceilings for the rectangular sufficient event.

This is an analytical consequence of the reviewed theorem, not a search over
auxiliary thresholds, a new optimization trial, or an actual-success upper bound.
"""
from datetime import datetime, timezone
from fractions import Fraction as F
import argparse
import hashlib
import json
from pathlib import Path

from .attainment_distributions import verified_single_look_constants, chi_square_cdf_interval
from .certified_numeric import Interval, normal_cdf_interval

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def serialized(value):
    return [str(F(value.lo)), str(F(value.hi))]


def rounded(value, *, upper=False, digits=9):
    q=F(value)*10**digits
    n=-(-q.numerator//q.denominator) if upper else q.numerator//q.denominator
    return f'{n//10**digits}.{n%10**digits:0{digits}d}'


def save(path, value):
    with path.open('x', encoding='utf-8') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def main(output):
    output=output.resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError('Use a new output directory inside the research workspace')
    sources=['research_v3/analyze_margin_condition_limits.py',
             'research_v3/attainment_distributions.py','research_v3/certified_numeric.py',
             'reviews/margin_sufficient_condition_next_task.md',
             'reviews/margin_sufficient_success_theorem.md',
             'reviews/margin_condition_verification_specification.md']
    hashes={name:sha(ROOT/name) for name in sources}
    output.mkdir(parents=True)
    for name in sources:
        target=output/'source_snapshot'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes())
    protocol={'created_at_utc':datetime.now(timezone.utc).isoformat(),
              'sample_sizes':[12,24,32], 'expected_rows':3,
              'source_hashes':hashes, 'arithmetic_digits':80,
              'formula':'C_nu=(1-F_chi_nu(c))*Phi(t*sqrt(c/nu))',
              'finite_q_formula':'C_nu_256=(F_chi_nu(256)-F_chi_nu(c))*Phi(t*sqrt(c/nu))',
              'auxiliary_thresholds_searched':False,'observed_response_files_read':[],
              'interpretation':'Ceilings for the rectangular coverage-and-attainment sufficient event only. Neither is an upper bound on actual algorithm success.',
              'comparison_probability':'19/20',
              'comparison_probability_is_application_requirement':False,
              'new_simulation_calls':0,'independent_confirmation_samples':0}
    save(output/'protocol.json',protocol)
    rows=[]
    for n in protocol['sample_sizes']:
        nu=n-1
        constants=verified_single_look_constants(nu)
        t,c=F(constants['student_upper_critical']),F(constants['chi_square_lower_critical'])
        a0=Interval.point(t)*(Interval.point(c)/nu).sqrt()
        cdf_c=chi_square_cdf_interval(c,nu)
        cdf_256=chi_square_cdf_interval(F(256),nu)
        phi=normal_cdf_interval(a0)
        ceiling=(1-cdf_c)*phi
        finite=(cdf_256-cdf_c)*phi
        assert F(ceiling.hi)<F(19,20)
        assert t*t*c/nu<F(31,20)**2
        rows.append({'N':n,'nu':nu,'constants':constants,
                     'a0_squared_exact':str(t*t*c/nu),'a0_interval':serialized(a0),
                     'cdf_c_interval':serialized(cdf_c),'cdf_256_interval':serialized(cdf_256),
                     'normal_factor_interval':serialized(phi),
                     'rectangular_event_supremum_interval':serialized(ceiling),
                     'finite_q_supremum_interval':serialized(finite),
                     'display_lower':rounded(ceiling.lo),'display_upper':rounded(ceiling.hi,upper=True),
                     'strictly_below_19_over_20':True,
                     'algorithm_success_upper_bound':False})
    save(output/'results.json',rows)
    result={'rows':3,'all_rectangular_suprema_strictly_below_19_over_20':True,
            'all_a0_squared_strictly_less_than_31_over_20_squared':True,
            'new_simulation_calls':0,'replayed_response_calls':0,
            'external_evaluation_calls':0,'independent_confirmation_samples':0,
            'results_sha256':sha(output/'results.json'),
            'interpretation':protocol['interpretation']}
    save(output/'summary.json',result)
    lines=['# 矩形充分事件的概率上限', '',
           '本结果是条件定理的三项固定解析推论，不搜索q*、z*或κ，不生成仿真或确认样本。', '',
           'Cν=(1−Fχν(c))Φ(t√(c/ν))是放宽辅助阈值至无穷时该矩形事件的概率上确界。任何有限q*、z*下的矩形事件概率都严格小于Cν。数值接口q*≤256对应的较小上确界亦在JSON中保存。', '',
           '**这些上限只限制此矩形充分事件，不限制实际算法的成功率。** 已有完整覆盖且达标积分可能大于这些上限，不能据此视为矛盾。η=0.95仅用于展示这一数学限制，未被指定为工程需求。', '',
           '| N | 自由度 | Cν下端（向下） | Cν上端（向上） | 小于0.95 |',
           '|---:|---:|---:|---:|---|']
    for r in rows:
        lines.append(f"| {r['N']} | {r['nu']} | {r['display_lower']} | {r['display_upper']} | 是 |")
    (output/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/margin_condition_limits_diagnostic')
    main(parser.parse_args().output)
