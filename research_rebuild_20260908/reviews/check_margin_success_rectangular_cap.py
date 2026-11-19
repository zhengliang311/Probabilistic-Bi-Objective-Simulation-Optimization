"""Exact rational checks supporting the rectangular-event ceiling proof.

This is not a threshold search, a simulation, or a new integration study.
Only Fraction arithmetic and the pre-existing three critical-constant records
are used; analytic normal-tail arguments are in the accompanying theorem note.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs/constructive_attainment_diagnostic/constants.json'
constants = json.loads(SOURCE.read_text(encoding='utf-8'))
simple_caps = {11: F(17,10), 23: F(11,5), 31: F(12,5)}
rows = []
for nu, simple in simple_caps.items():
    record = constants[str(nu)]
    t, c = F(record['student_upper_critical']), F(record['chi_square_lower_critical'])
    square = t*t*c/nu
    assert square < simple < F(31,20)**2
    rows.append({'N':nu+1, 'nu':nu, 't_exact':str(t), 'c_exact':str(c),
                 't_squared_c_over_nu_exact':str(square),
                 'strict_simple_upper':str(simple),
                 'strict_square_upper':str(F(31,20)**2)})

power = F(11839,12800)**16
integer_difference = 7*11839**16 - 2*12800**16
assert power > F(2,7) and integer_difference > 0
assert 2*F(22,7) < F(18,7)**2
mills_lower = F(31,20)/(1+F(31,20)**2)*F(7,18)*F(2,7)
assert mills_lower == F(620,12249) > F(1,20)
result = {'status':'passed', 'method':'exact Fraction inequalities plus analytic proof in margin_sufficient_success_theorem.md',
          'constant_source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          'critical_rows':rows,
          'exponential_lower_power_exact':str(power),
          'positive_integer_difference':str(integer_difference),
          'strict_normal_tail_lower_at_31_over_20':str(mills_lower),
          'strict_rectangle_probability_upper':str(1-mills_lower),
          'target_19_over_20_excluded_for_this_rectangular_event':True,
          'scope':'A conservative sufficient-event ceiling, not an upper bound for the actual procedure or all algorithms.',
          'new_simulation_calls':0, 'threshold_scan_rows':0, 'new_integration_calls':0}
destination = ROOT / 'reviews/margin_success_rectangular_cap_exact_check.json'
destination.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
