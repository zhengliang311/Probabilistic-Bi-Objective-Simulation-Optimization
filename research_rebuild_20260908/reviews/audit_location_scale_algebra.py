"""Independent deterministic checks; no production inference or simulator imports."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def check():
    theta_domain = (F(-2, 5), F(2, 5))
    variance_domain = (F(1, 4), F(4))
    error_cases = 0
    minimum_slack = None
    for scale, predictor, center, radius, theta, variance, side in product(
        (F(3, 100), F(1, 10), F(1, 2)),
        (F(-3, 5), F(0), F(3, 5)),
        (F(-1), F(-1, 5), F(0), F(1, 5), F(1)),
        (F(0), F(1, 2**20), F(1, 50)),
        (F(-2, 5), F(-1, 5), F(0), F(1, 5), F(2, 5)),
        (F(1, 4), F(1, 2), F(1), F(2), F(4)),
        (-1, 0, 1),
    ):
        innovation = side * radius
        actual = (center + innovation - theta)**2/(2*variance*scale**2)
        actual -= (center + innovation - predictor)**2/(2*scale**2)
        midpoint = (center-theta)**2/(2*variance*scale**2)
        midpoint -= (center-predictor)**2/(2*scale**2)
        expanded_difference = innovation*((center-theta)/variance-(center-predictor))/scale**2
        expanded_difference += innovation**2*(1/variance-1)/(2*scale**2)
        assert actual-midpoint == expanded_difference
        bound = radius*(max(abs(center-t) for t in theta_domain)/variance_domain[0]
                        + abs(center-predictor))/scale**2
        bound += radius**2*max(abs(1/v-1) for v in variance_domain)/(2*scale**2)
        slack = bound-abs(expanded_difference)
        assert slack >= 0
        minimum_slack = slack if minimum_slack is None else min(minimum_slack,slack)
        error_cases += 1
    profile_cases = 0
    for centers, theta_box, variance_box in product(
        ((F(0),F(0),F(0)), (F(-1,5),F(1,10),F(1,3)), (F(1),F(2),F(3))),
        ((F(-2,5),F(2,5)), (F(-2,5),F(-1,5)), (F(1,5),F(2,5))),
        ((F(1,4),F(1,2)), (F(1,2),F(2)), (F(2),F(4))),
    ):
        scales = (F(1,10),F(1,5),F(1,2))
        t0 = sum(1/s**2 for s in scales)
        t1 = sum(c/s**2 for c,s in zip(centers,scales))
        t2 = sum(c*c/s**2 for c,s in zip(centers,scales))
        theta_star = min(theta_box[1],max(theta_box[0],t1/t0))
        residual = t2-2*theta_star*t1+theta_star**2*t0
        assert residual >= 0
        variance_star = min(variance_box[1],max(variance_box[0],residual/len(centers)))
        for i in range(17):
            theta = theta_box[0]+(theta_box[1]-theta_box[0])*F(i,16)
            assert residual <= t2-2*theta*t1+theta*theta*t0
            variance = variance_box[0]+(variance_box[1]-variance_box[0])*F(i,16)
            derivative_numerator = len(centers)*variance-residual
            if variance < variance_star:
                assert derivative_numerator <= 0
            if variance > variance_star:
                assert derivative_numerator >= 0
            profile_cases += 1
    return {'exact_error_identity_and_global_envelope_cases':error_cases,
            'minimum_exact_error_slack':str(minimum_slack),
            'profile_quadratic_and_derivative_checks':profile_cases,
            'production_inference_imported':False,'simulation_calls':0,
            'interpretation':'deterministic implementation checks supplement, not replace, the full analytic proof'}


if __name__=='__main__':
    result=json.dumps(check(),indent=2)
    Path(__file__).with_name('location_scale_algebra_audit.json').write_text(result+'\n',encoding='utf8')
    print(result)
