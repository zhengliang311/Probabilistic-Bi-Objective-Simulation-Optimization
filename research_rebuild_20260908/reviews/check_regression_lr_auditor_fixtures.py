"""Deterministic correctness fixtures for the independent LR auditor, no data."""
from pathlib import Path
import importlib.util
import json
import hashlib
import datetime
import time
import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'reviews/audit_regression_lr_output.py'
spec=importlib.util.spec_from_file_location('independent_lr_auditor',path)
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
mp.mp.dps=90
start=time.monotonic();cases=[]
for label,h,w,conditional in [('interior','1','0','1'),('upper_face','1','.4','.84'),
                               ('lower_face','1','-.4','.84'),('intercept_only','1','1','0')]:
    h,w,conditional=map(mp.mpf,(h,w,conditional))
    mu=mean=mp.mpf('-.45');W=mp.mpf(54);critical=mp.mpf(15);n=60
    scale=mp.mpf('.4');cov=mp.mpf(1);bounds=(mp.mpf('-.7'),mp.mpf('-.2'));v=mp.mpf(1)
    value,derivative,second,branch=a.numeric_point(v,mean,mu,W,critical,n,h,w,conditional,cov,scale,bounds)
    def direct(v):
        R=v*(critical+n-n*mp.log(n*v/W))-W
        left=max(bounds[0],mu-mp.sqrt(R*cov));right=min(bounds[1],mu+mp.sqrt(R*cov))
        def obj(e):
            return mean+w*(e-mu)/cov+mp.sqrt(max(mp.mpf(0),conditional*(R-(e-mu)**2/cov)))
        ratio=(mp.sqrt(5)-1)/2;lo,hi=left,right
        for _ in range(410):
            p=hi-ratio*(hi-lo);q=lo+ratio*(hi-lo)
            if obj(p)<obj(q):lo=p
            else:hi=q
        support=max(obj(left),obj(right),obj((lo+hi)/2))
        return support+mp.mpf('1.281551565545')*scale*mp.sqrt(v)
    reference=direct(v)
    assert abs(value-reference)<mp.mpf('1e-80')
    step=mp.mpf('1e-20')
    finite_d=(direct(v+step)-direct(v-step))/(2*step)
    assert abs(derivative-finite_d)<mp.mpf('1e-35') and second<0
    for i in range(21):
        x=mp.mpf('.5')+mp.mpf('1.1')*i/20
        assert direct(x)<=value+derivative*(x-v)+mp.mpf('1e-75')
    cases.append({'case':label,'branch':branch,'global_tangent_check_points':21,'status':'passed'})
result={'status':'passed','cases':cases,'raw_response_values_read':0,'sampler_calls':0,
    'production_inference_imports':[],'scope':'four deterministic algebra fixtures with independent scalar intercept maximization and centered derivative difference; no performance panel',
    'audit_source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
    'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.monotonic()-start}
out=ROOT/'reviews/regression_lr_auditor_fixture_check.json'
if out.exists():raise FileExistsError(out)
out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result))
