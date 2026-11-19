"""Independent public-geometry and radial-calibration audit (schema in progress).

No production mathematical module, observation parser, sampler or inference
function is imported. Formal output auditing is enabled only after its complete
single-query/engine schema has been checked; fixtures never run a study.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from math import lcm
from pathlib import Path
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
PUBLIC_PATH='outputs/full_domain_budget_performance/public_model.json'
PREPARED_PATH='outputs/full_domain_budget_performance/prepared_designs.json'
PUBLIC_SHA='8aa04692255e4b865f0c7033a77e73341856d9ca1ffe05575fd4237beabfff2e'
PREPARED_SHA='cd56d44f48d6c8c783be4d5192fb6a0c06402be4d6609b2370d9154117e4a923'
Z=F(1281551565545,10**12)
NU=3119
TARGET=F(19,20)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def interval(values):
    assert len(values)==2
    a,b=map(F,values);assert a<=b
    return a,b


def add(a,b):return a[0]+b[0],a[1]+b[1]
def subtract(a,b):return a[0]-b[1],a[1]-b[0]
def multiply(a,b):
    values=[x*y for x in a for y in b]
    return min(values),max(values)
def divide(a,b):
    assert b[0]>0
    return multiply(a,(1/b[1],1/b[0]))
def square(a):
    return (F(0) if a[0]<=0<=a[1] else min(x*x for x in a),max(x*x for x in a))
def encloses(saved,expected):
    a,b=interval(saved);assert a<=expected[0]<=expected[1]<=b
def probability(values):
    a,b=interval(values);assert 0<=a<=b<=1
    return a,b
def m(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator
def contains_numeric(saved,value,tolerance='1e-65'):
    a,b=interval(saved);tol=mp.mpf(tolerance)
    assert m(a)-tol<=value<=m(b)+tol,(str(a),str(value),str(b))


def inverse(matrix):
    n=len(matrix)
    assert n and all(len(row)==n for row in matrix)
    work=[[F(value) for value in row]+[F(i==j) for j in range(n)] for i,row in enumerate(matrix)]
    for column in range(n):
        pivot=next(row for row in range(column,n) if work[row][column])
        work[column],work[pivot]=work[pivot],work[column]
        value=work[column][column];work[column]=[x/value for x in work[column]]
        for row in range(n):
            if row!=column:
                coefficient=work[row][column]
                if coefficient:work[row]=[a-coefficient*b for a,b in zip(work[row],work[column])]
    assert [row[:n] for row in work]==[[F(i==j) for j in range(n)] for i in range(n)]
    return [row[n:] for row in work]


def public_geometry(public,prepared):
    """Rebuild the entire public Gram and inverse using an independent integer scaling."""
    controls=list(product(range(5),repeat=5))
    features=[(F(1),*(F(value,4) for value in row)) for row in controls]
    assert [tuple(map(F,row)) for row in public['features']]==features
    scales=[]
    for row in controls:
        a,r,b,d,h=(F(value,4) for value in row)
        scales.append(F(52,100)-F(8,100)*r-F(6,100)*b-F(7,100)*d-F(4,100)*h+F(4,100)*a*(1-a))
    assert list(map(F,public['scales']))==scales and all(s>0 for s in scales)
    assert public['regression_rank']==6 and prepared['regression_rank']==6
    assert prepared['sample_size']==3125 and prepared['degrees']==NU
    assert prepared['sampling_keys']==list(range(3125))
    assert prepared['public_identity']==public['public_identity']
    assert list(map(F,public['intercept_bounds']))==[F(-7,10),F(-1,5)]
    assert list(map(F,public['variance_bounds']))==[F(1,2),F(8,5)]
    assert all(F(value)==0 for value in public['offsets'])
    scaled_s=[s*400 for s in scales];assert all(value.denominator==1 for value in scaled_s)
    denominators=[int(value)**2 for value in scaled_s]
    common=lcm(*denominators)
    A=[[0]*6 for _ in range(6)]
    integer_features=[(4,*row) for row in controls]
    for f,denominator in zip(integer_features,denominators):
        weight=common//denominator
        for i in range(6):
            for j in range(i,6):A[i][j]+=weight*f[i]*f[j]
    for i in range(6):
        for j in range(i):A[i][j]=A[j][i]
    precision=[[F(10000*value,common) for value in row] for row in A]
    Ai=inverse(A);inverse_denominator=lcm(*(x.denominator for row in Ai for x in row))
    B=[[int(value*inverse_denominator) for value in row] for row in Ai]
    covariance=[[F(common*value,10000*inverse_denominator) for value in row] for row in B]
    assert precision==[list(map(F,row)) for row in prepared['precision_matrix_exact']]
    assert covariance==[list(map(F,row)) for row in prepared['inverse_precision_exact']]
    assert [[sum((precision[i][k]*covariance[k][j] for k in range(6)),F(0)) for j in range(6)] for i in range(6)]==[[F(i==j) for j in range(6)] for i in range(6)]
    h_values=[];hat=[]
    for f,denominator in zip(integer_features,denominators):
        quadratic=sum(f[i]*B[i][j]*f[j] for i in range(6) for j in range(6))
        value=F(common*quadratic,160000*inverse_denominator)
        h_values.append(value);hat.append(F(common*quadratic,inverse_denominator*denominator))
    assert all(value>0 for value in h_values) and all(0<value<=1 for value in hat)
    assert sum(hat,F(0))==6
    assert prepared['geometry_columns']==['leverage','intercept_covariance','slope_leverage','conditional_leverage']
    assert len(prepared['design_geometry_exact'])==3125
    for f,value,saved in zip(integer_features,h_values,prepared['design_geometry_exact']):
        w=F(common*sum(f[i]*B[i][0] for i in range(6)),40000*inverse_denominator)
        slope=F(common*sum(f[i]*B[i][j]*f[j] for i in range(1,6) for j in range(1,6)),160000*inverse_denominator)
        conditional=value-w*w/covariance[0][0]
        assert list(map(F,saved))==[value,w,slope,conditional]
    squares=[Z*Z*s*s/h for s,h in zip(scales,h_values)]
    minimum,maximum=min(squares),max(squares)
    return {'features':features,'scales':scales,'precision':precision,'covariance':covariance,
            'h':h_values,'hat':hat,'k_squared':squares,
            'minimum_keys':[i for i,value in enumerate(squares) if value==minimum],
            'maximum_keys':[i for i,value in enumerate(squares) if value==maximum]}


def check_geometry(saved,public,prepared):
    rebuilt=public_geometry(public,prepared)
    for key,value in dict(rank=6,degrees=NU,sample_count=3125,design_count=3125,control_variables=5,
                          candidate_levels_per_variable=[5]*5,public_identity=public['public_identity'],
                          prepared_identity=prepared['prepared_identity'],sampling_keys=list(range(3125)),
                          matrix_entries_reconstructed=36,public_leverages_reconstructed=3125,public_scale_count=3125).items():assert saved[key]==value,key
    assert list(map(F,saved['levels_exact']))==[F(i,4) for i in range(5)] and F(saved['z_plus_exact'])==Z
    assert [list(map(F,row)) for row in saved['precision_matrix_exact']]==rebuilt['precision']
    assert [list(map(F,row)) for row in saved['inverse_precision_exact']]==rebuilt['covariance']
    assert list(map(F,saved['h_exact']))==rebuilt['h']
    assert list(map(F,saved['hat_diagonal_exact']))==rebuilt['hat'] and F(saved['hat_trace_exact'])==6
    assert list(map(F,saved['k_squared_exact']))==rebuilt['k_squared']
    for prefix,function in [('min',min),('max',max)]:
        value=function(rebuilt['k_squared']);root=interval(saved['k_'+prefix+'_interval'])
        assert 0<root[0] and root[0]**2<=value<=root[1]**2
        assert F(saved['k_'+prefix+'_squared_exact'])==value
        assert saved['k_'+prefix+'_keys']==[i for i,item in enumerate(rebuilt['k_squared']) if item==value]
    assert saved['matrix_inverse_and_full_record_identity_verified'] is True
    for key in ('new_scalar_responses','old_response_values_parsed','new_statistical_fits','new_recommendations','random_generator_calls'):assert saved[key]==0
    return rebuilt


def numeric_chi_square6_cdf(q):
    q=m(q);assert q>=0
    u=q/2
    return 1-mp.exp(-u)*(1+u+u*u/2)


def numeric_radial_survival(h):
    h=m(h);assert h>=0
    u=h*h/2
    return mp.exp(-u)*(1+u+u*u/2)


def numeric_chi_square3119_cdf(q):
    q=m(q);assert q>=0
    return mp.gammainc(mp.mpf(NU)/2,0,q/2,regularized=True)


def numeric_radial_ratio(h,c,k_min,k_max):
    h,c=m(h),m(c)
    if h==c:return mp.mpf(1)
    k=k_max if h<c else k_min
    return (h+k)/(c+k)


def radial_ratio_interval(h,c,k_min,k_max):
    h,c=F(h),F(c);assert h>=0 and c>=0
    if h==c:return F(1),F(1)
    lo,hi=interval(k_max if h<c else k_min)
    assert lo>0
    values=[(h+k)/(c+k) for k in (lo,hi)]
    return min(values),max(values)


def reliable_sign(bounds):
    a,b=probability(bounds)
    return 'below_target' if b<TARGET else 'at_or_above_target' if a>=TARGET else 'undetermined'


def synthetic_fixtures():
    started=time.monotonic()
    A=[[F(3),F(1)],[F(1),F(2)]];C=inverse(A)
    assert C==[[F(2,5),F(-1,5)],[F(-1,5),F(3,5)]]
    assert radial_ratio_interval(F(3),F(3),(F(1),F(2)),(F(4),F(5)))==(F(1),F(1))
    assert radial_ratio_interval(F(1),F(3),(F(1),F(2)),(F(4),F(5)))==(F(5,7),F(3,4))
    assert radial_ratio_interval(F(5),F(3),(F(1),F(2)),(F(4),F(5)))==(F(7,5),F(3,2))
    assert reliable_sign(['94/100','19/20'])=='undetermined'
    assert reliable_sign(['19/20','97/100'])=='at_or_above_target'
    assert F(39,40)**2==F(1521,1600)>TARGET
    assert F(700,2**16)>F(1,100)  # Sixteen halvings alone do not prove the goal.
    return {'status':'passed_synthetic_radial_contract','audit_mode':'fixtures',
            'exact_inverse_fixture':1,'radial_ratio_branch_fixtures':3,'probability_boundary_fixtures':2,
            'sixteen_halvings_not_unconditional_precision':True,
            'new_integrals_executed':0,'new_reference_integrals':0,'new_scalar_responses':0,
            'raw_response_values_parsed':0,'rng_calls':0,'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['fixtures'],required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    result=synthetic_fixtures()
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),audit_source_sha256=sha(__file__))
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
