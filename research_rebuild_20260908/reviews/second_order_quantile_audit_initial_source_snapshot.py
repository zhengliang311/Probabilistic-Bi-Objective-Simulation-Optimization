"""Independent second-order directional probability audit; no RNG or fits.

Only pure functions from the frozen independent first-order auditor are reused.
The earlier 180-second quadrature reference is read, never executed or extended.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
PURE_HELPER=ROOT/'reviews/audit_directional_quantile_numeric.py'
PURE_HELPER_SHA='46f826c8375880ce9e1cbc2600b968ca1e8441deeb7d72b7101118e4caffd104'
OLD_REFERENCES=ROOT/'reviews/directional_quantile_reference_integrals.json'
OLD_REFERENCES_SHA='2a1f23a45981a5883c9c7b187d9ae4072ade9703e5638e4a9d3b5464e45643fa'
OLD_AUDIT=ROOT/'reviews/directional_quantile_output_independent_audit.json'
OLD_AUDIT_SHA='5e9609933862cf169bb83d07c770a87202b8225d857eb76a3c99fcdbda816324'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_helper():
    assert sha(PURE_HELPER)==PURE_HELPER_SHA
    spec=importlib.util.spec_from_file_location('frozen_independent_direction_helpers',PURE_HELPER)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old=load_helper()


def interval(value):
    return old.interval_pair(value)


def interval_add(a,b):
    return a[0]+b[0],a[1]+b[1]


def interval_multiply(a,b):
    values=[a[i]*b[j] for i in (0,1) for j in (0,1)]
    return min(values),max(values)


def normal_density(x):
    return mp.exp(-x*x/2)/mp.sqrt(2*mp.pi)


def exact_box_midpoint(box):
    return [sum((F(x) for x in pair),F(0))/2 for pair in box]


def gaussian_centered_moments(box):
    probabilities=[old.normal_cdf(old.m(b))-old.normal_cdf(old.m(a)) for a,b in box]
    mid=exact_box_midpoint(box)
    result=[]
    for j,(a,b) in enumerate(box):
        marginal=normal_density(old.m(a))-normal_density(old.m(b))-old.m(mid[j])*probabilities[j]
        result.append(marginal*mp.fprod(p for i,p in enumerate(probabilities) if i!=j))
    return result


def extended_sf_derivatives(r,degrees):
    """Independent formulas for g and its two derivatives, including r<=0."""
    if r<=0:
        return mp.mpf(1),mp.mpf(0),mp.mpf(0)
    coefficient=2*(mp.mpf(degrees)/2)**(mp.mpf(degrees)/2)/mp.gamma(mp.mpf(degrees)/2)
    exponential=mp.exp(-degrees*r*r/2)
    return (old.chi_square_survival(degrees*r*r,degrees),
            -coefficient*r**(degrees-1)*exponential,
            coefficient*r**(degrees-2)*exponential*(degrees*r*r-(degrees-1)))


def hessian_supremum(lower,upper,degrees):
    lower=max(mp.mpf(0),lower);upper=max(mp.mpf(0),upper)
    assert lower<=upper
    candidates=[lower,upper]
    for sign in (-1,1):
        root=mp.sqrt((2*degrees-1+sign*mp.sqrt(8*degrees-7))/(2*degrees))
        if lower<=root<=upper:
            candidates.append(root)
    return max(abs(extended_sf_derivatives(x,degrees)[2]) for x in candidates)


def numeric_reduced_lines(geometry,critical):
    """Two p1 envelope extremes or five p2 folded lines, with exact original keys."""
    directions=old.numeric_directions(geometry)
    c=old.m(critical)
    if geometry['rank']==1:
        selected=(0,4)  # s_max representative key 0, s_min representative key 4.
        return {i:(k/(c+k),[-d[0]/(c+k)]) for i in selected for d,k in [directions[i]]}
    return {i:(k/(c+k),[-d[0]/(c+k),abs(d[1])/(c+k)])
            for i in range(5) for d,k in [directions[i]]}


def affine_range(line,box):
    intercept,slopes=line
    lower=upper=intercept
    for slope,(left,right) in zip(slopes,box):
        values=[slope*old.m(left),slope*old.m(right)]
        lower+=min(values);upper+=max(values)
    return lower,upper


def fixtures():
    started=time.monotonic()
    with mp.workdps(90):
        for degrees in (7,8):
            assert extended_sf_derivatives(mp.mpf(-1),degrees)==(mp.mpf(1),mp.mpf(0),mp.mpf(0))
            assert extended_sf_derivatives(mp.mpf(0),degrees)==(mp.mpf(1),mp.mpf(0),mp.mpf(0))
            for r in (mp.mpf('0.2'),mp.mpf('0.8'),mp.mpf('1.7')):
                fun=lambda x:old.chi_square_survival(degrees*x*x,degrees)
                _,first,second=extended_sf_derivatives(r,degrees)
                assert abs(mp.diff(fun,r)-first)<mp.mpf('1e-75')
                assert abs(mp.diff(fun,r,2)-second)<mp.mpf('1e-75')
            supremum=hessian_supremum(mp.mpf(-2),mp.mpf(3),degrees)
            for j in range(61):
                assert abs(extended_sf_derivatives(mp.mpf(j)/20,degrees)[2])<=supremum+mp.mpf('1e-75')
        symmetric=[[F(-2),F(2)]]
        assert abs(gaussian_centered_moments(symmetric)[0])<mp.mpf('1e-80')
        assert gaussian_centered_moments([[F(0),F(2)]])[0]<0
        assert gaussian_centered_moments([[F(-2),F(0)]])[0]>0
        for rank in (1,2):
            geometry=old.public_geometry(rank)
            for c in map(F,(0,2,4,8,10)):
                reduced=numeric_reduced_lines(geometry,c)
                for x in (F(-5),F(-1),F(0),F(1),F(5)):
                    for y in ((F(0),F(1),F(4)) if rank==2 else (F(0),)):
                        point=[old.m(x)]+([old.m(y)] if rank==2 else [])
                        original=max([mp.mpf(0)]+[(k-sum(a*z for a,z in zip(d,point)))/(old.m(c)+k) for d,k in old.numeric_directions(geometry)])
                        folded=max([mp.mpf(0)]+[a+sum(b*z for b,z in zip(slopes,point)) for a,slopes in reduced.values()])
                        assert abs(original-folded)<mp.mpf('1e-75')
        # A center winner fails to dominate throughout this box.
        assert affine_range((mp.mpf('0.1'),[mp.mpf(1)]),[[F(-1),F(1)]])[0]<0
        assert interval_multiply((F(-2),F(-1)),(F(-3),F(4)))==(F(-8),F(6))
    return {'status':'passed_synthetic_mathematical_checks','audit_mode':'fixtures',
            'derivative_points_independently_differentiated':6,
            'centered_moment_sign_cases':3,'reduced_envelope_synthetic_points':100,
            'new_scalar_responses':0,'new_recommendations':0,'new_reference_integrals':0,
            'formal_geometry_executions':0,'rng_calls':0,
            'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['fixtures'],required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    result=fixtures()
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),
                  audit_source_sha256=sha(__file__),pure_helper_sha256=PURE_HELPER_SHA)
    with args.output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
        stream.write('\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
