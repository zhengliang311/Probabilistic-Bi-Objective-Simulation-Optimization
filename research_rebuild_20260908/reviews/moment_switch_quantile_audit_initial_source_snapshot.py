"""Independent audit of Gaussian moments and switching corrections.

Only frozen independent mathematical helpers are imported. No production
integrator, random generator, estimator or old numerical reference is executed.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import heapq
import importlib.util
import json
from pathlib import Path
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
HELPER_PATH=ROOT/'reviews/audit_second_order_quantile.py'
HELPER_SHA='4da9fc614bc9b42e726a722cda053cdd76afc46fe53dbf22ad72ce6d40fcb624'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def helper():
    assert sha(HELPER_PATH)==HELPER_SHA
    spec=importlib.util.spec_from_file_location('independent_frozen_second_order_helpers',HELPER_PATH)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


prev=helper()
old=prev.old
interval=prev.interval
add=prev.interval_add
multiply=prev.interval_multiply
encloses=prev.encloses_exact


def subtract(a,b):return a[0]-b[1],a[1]-b[0]
def scale(a,b):return multiply(a,(F(b),F(b)))
def interval_sum(values):
    result=(F(0),F(0))
    for value in values:result=add(result,value)
    return result


def numeric_moments(box):
    """Independent signed truncated central moments, with full off-diagonals."""
    rank=len(box);mass=[];first=[];second=[]
    for lower,upper in box:
        l,u=old.m(lower),old.m(upper);center=(l+u)/2
        mu=old.normal_cdf(u)-old.normal_cdf(l)
        dl,du=prev.normal_density(l),prev.normal_density(u)
        mass.append(mu)
        first.append(dl-du-center*mu)
        second.append((1+center*center)*mu+(l-2*center)*dl-(u-2*center)*du)
    M=[first[j]*mp.fprod(mass[k] for k in range(rank) if k!=j) for j in range(rank)]
    J=[[second[j]*mp.fprod(mass[k] for k in range(rank) if k!=j) if j==i else
        first[j]*first[i]*mp.fprod(mass[k] for k in range(rank) if k not in (i,j))
        for i in range(rank)] for j in range(rank)]
    return mp.fprod(mass),M,J


def numeric_h1(rlo,rhi,degrees):
    assert rlo<=rhi
    points=[max(mp.mpf(0),rlo),max(mp.mpf(0),rhi)]
    stationary=mp.sqrt(mp.mpf(degrees-1)/degrees)
    if rlo<=stationary<=rhi:points.append(stationary)
    return max(abs(prev.extended_sf_derivatives(x,degrees)[1]) for x in points)


def numeric_difference_moments(box,direction,center_value):
    mu,M,J=numeric_moments(box)
    alpha=center_value*mu+sum(e*m for e,m in zip(direction,M))
    beta=center_value**2*mu+2*center_value*sum(e*m for e,m in zip(direction,M))
    beta+=sum(direction[j]*direction[k]*J[j][k] for j in range(len(box)) for k in range(len(box)))
    return mu,alpha,beta


def numeric_positive_part_one_dimension(box,slope,center_value):
    lower,upper=map(old.m,box[0]);center=(lower+upper)/2
    if slope==0:return max(mp.mpf(0),center_value)*(old.normal_cdf(upper)-old.normal_cdf(lower))
    root=center-center_value/slope
    if slope>0:lower=max(lower,root)
    else:upper=min(upper,root)
    if upper<=lower:return mp.mpf(0)
    mu=old.normal_cdf(upper)-old.normal_cdf(lower)
    centered=prev.normal_density(lower)-prev.normal_density(upper)-center*mu
    return center_value*mu+slope*centered


def synthetic_fixtures():
    started=time.monotonic();scalar_integrals=0;positive_cases=0
    with mp.workdps(90):
        for box in ([[F(-2),F(2)]],[[F(0),F(2)]],[[F(-2),F(0)]],[[F(3),F(3001,1000)]]):
            mu,M,J=numeric_moments(box);l,u=map(old.m,box[0]);center=(l+u)/2
            for power,value in ((0,mu),(1,M[0]),(2,J[0][0])):
                direct=mp.quad(lambda z:(z-center)**power*prev.normal_density(z),[l,u]);scalar_integrals+=1
                assert abs(direct-value)<mp.mpf('1e-78')
            for slope in (mp.mpf(-2),mp.mpf(0),mp.mpf(3)):
                for d in (mp.mpf('-0.2'),mp.mpf(0),mp.mpf('0.4')):
                    _,alpha,beta=numeric_difference_moments(box,[slope],d)
                    actual=numeric_positive_part_one_dimension(box,slope,d)
                    bound=(alpha+mp.sqrt(max(mp.mpf(0),mu*beta)))/2
                    assert actual>=-mp.mpf('1e-78') and actual<=bound+mp.mpf('1e-78')
                    positive_cases+=1
        box=[[F(0),F(2)],[F(-2),F(0)]]
        mu,M,J=numeric_moments(box)
        assert M[0]<0<M[1] and J[0][1]==J[1][0]<0
        b=[mp.mpf(1),mp.mpf(1)]
        quadratic=sum(b[j]*b[k]*J[j][k] for j in range(2) for k in range(2))
        assert 0<=quadratic<J[0][0]+J[1][1] and quadratic<=4*mu
        assert J[0][0]*J[1][1]-J[0][1]**2>=0
        for degrees in (7,8):
            lo,hi=mp.mpf('-0.2'),mp.mpf(2)
            bound=numeric_h1(lo,hi,degrees)
            for j in range(81):assert abs(prev.extended_sf_derivatives(lo+(hi-lo)*j/80,degrees)[1])<=bound+mp.mpf('1e-78')
        assert subtract((F(-2),F(3)),(F(4),F(5)))==(F(-7),F(-1))
        assert scale((F(-2),F(3)),F(-2))==(F(-6),F(4))
    return {'status':'passed_synthetic_mathematical_checks','audit_mode':'fixtures',
            'synthetic_scalar_moment_integrals':scalar_integrals,'one_dimensional_positive_part_cases':positive_cases,
            'signed_cross_moment_cases':1,'h1_degrees_checked':[7,8],
            'formal_geometry_executions':0,'new_reference_integrals':0,'old_reference_integrals_repeated':0,
            'rng_calls':0,'new_scalar_responses':0,'performance_results_parsed':0,
            'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['fixtures'],required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    result=synthetic_fixtures()
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),audit_source_sha256=sha(__file__),
                  pure_helper_sha256=HELPER_SHA)
    with args.output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
