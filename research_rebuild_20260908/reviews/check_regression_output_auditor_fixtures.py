"""Four deterministic algebraic fixtures for the independent output auditor.

These test support/emptiness comparisons using a prescribed positive definite
matrix, not a simulated or fitted regression study. No original responses or
production inference module are read. Repeated synthetic candidates only meet
the fixed grid-length contract and carry no benchmark interpretation.
"""
from fractions import Fraction as F
from pathlib import Path
import hashlib
import importlib.util
import json
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('independent_regression_auditor',ROOT/'reviews/audit_regression_information_output.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


def interval(value): return [str(value),str(value)]


def main():
    output=ROOT/'reviews/regression_information_auditor_fixture_check.json'
    if output.exists(): raise FileExistsError(output)
    started=time.monotonic();checks=[]
    for name in ('tangent_intercept','upper_slab_face','valid_conservative_outer','strict_empty'):
        p=1 if name in ('tangent_intercept','strict_empty') else 6
        arm=audit.ARMS[0 if p==1 else 1];n=60;nu=n-p
        mu=F(-4,5) if name=='tangent_intercept' else F(-8001,10000) if name=='strict_empty' else F(-1,4)
        coefficients=(mu,) if p==1 else (mu,F(-1,5),F(0),F(0),F(0),F(0))
        inverse=tuple(tuple(F(1,100) if i==j else F(0) for j in range(p)) for i in range(p))
        phi=(F(1),) if p==1 else (F(1),F(1),F(0),F(0),F(0),F(0))
        geometry=(F(1,100),F(1,100),F(0),F(0)) if p==1 else (F(1,50),F(1,100),F(1,100),F(1,100))
        s=F(1,4) if p==1 else F(1,8);z=F('1.281551565545')
        design={'rank':p,'inverse':inverse,'k':F(1),'chi':F(nu),'z':z}
        data={'designs':{arm:{n:design}},'models':{arm:{'public_identity':'synthetic_support_fixture'}}}
        numeric={'prepared_mp':{(arm,n):[(tuple(audit.m(x) for x in phi),*(audit.m(x) for x in geometry),mp.mpf(0),audit.m(s))]*3125},
                 'minimum_distance_to_risk_grid_integer':mp.inf,'alternative_conservative_grid_matches':0,
                 'retained_outer_set_exact_emptiness_unresolved_records':0}
        empty=name=='strict_empty'
        if p==1:
            support=audit.m(mu+F(1,10));branch='intercept_only_exact'
        elif name=='upper_slab_face':
            # Circle of radius .1 about (-.25,-.2), clipped at b0=-.2.
            support=mp.mpf('-.4')+mp.sqrt(3)/20;branch='upper_slab_face'
        else:
            # Two independently valid Cauchy upper bounds, deliberately used
            # conservatively even though exact support is available here.
            support=min(mp.mpf('-.45')+mp.sqrt(2)/10,mp.mpf('-.3'))
            branch='conservative_prior_cauchy_outer'
        integer=int(mp.ceil((support+audit.m(z*s))*10**12))
        grid=[] if empty else [integer]*3125
        rec={'run_id':name,'regression_rank':p,'budget':n,'degrees':nu,'public_identity':'synthetic_support_fixture',
             'coefficient_estimate_intervals':[interval(x) for x in coefficients],
             'sse_interval':interval(F(nu)),'sse_natural_interval':interval(F(nu)),
             'sse_nonnegative_intersection_applied':False,'variance_estimate_interval':interval(F(1)),
             'ellipsoid_radius_squared_interval':interval(F(1)),
             'variance_upper_uncapped_interval':interval(F(1)),'variance_upper_used_interval':interval(F(1)),
             'intercept_projection_interval':[str(mu-F(1,10)),str(mu+F(1,10))],
             'intercept_intersection_empty':empty,'variance_intersection_empty':False,
             'empty_parameter_intersection':empty,'risk_quantum_exact':'1/1000000000000',
             'upper_risk_grid':grid,'upper_risk_grid_status':'empty_parameter_intersection_no_numeric_grid' if empty else 'full_domain',
             'accepted_keys':[] if empty or integer>0 else list(range(3125)),
             'recommended_keys':[] if empty else [0],
             'support_branch_counts':{} if empty else {branch:3125}}
        count=audit.check_recommendation(rec,arm,n,(coefficients,F(nu)),data,numeric)
        assert count==(0 if empty else 3125)
        if name=='valid_conservative_outer': assert numeric['alternative_conservative_grid_matches']==3125
        checks.append({'fixture':name,'status':'passed','risk_entries_checked':count,
                       'alternative_conservative_matches':numeric['alternative_conservative_grid_matches']})
    result={'status':'passed','checks':checks,'raw_response_records_read':0,'sampler_calls':0,'random_generators_created':0,
            'scope':'four deterministic algebraic support/emptiness fixtures for the auditor; no source-world panel, inference fitting, or statistical confirmation',
            'elapsed_seconds':time.monotonic()-started,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (Path(__file__),ROOT/'reviews/audit_regression_information_output.py')}}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'passed','fixtures':len(checks),'elapsed_seconds':result['elapsed_seconds']}))


if __name__=='__main__': main()
