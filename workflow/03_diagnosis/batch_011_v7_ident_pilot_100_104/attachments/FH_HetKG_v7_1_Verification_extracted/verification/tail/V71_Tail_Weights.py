"""Calculate data-scaled shrinkage on stored V71_Shadow_Replay.py JSON.
Usage: python -B V71_Tail_Weights.py RZ.json MG.json ED.json Null.json Skew.json Spectral.json
The inputs are fixed prequential forecasts. No alternative weight feeds back into v7.
"""
import sys,json
def shrink(a):
    A,B,V,C=a['num'],a['den'],a['V_null'],a['G_minus_N']
    if B<=0 or A<=0 or A*A<=V:
        return 0.
    s=1.-V/(A*A)
    x=min(1.,s*A/B)
    v=C+x*(2*A-x*B/s)
    return x if v>0 else 0.
out=[]
for filename in sys.argv[1:]:
    d=json.load(open(filename))
    for a in d['history']:
        assert abs(a['D_tail']-a['G_minus_N']-2*a['num']+a['den'])<1e-9
    t=d['history'][-1]
    out.append(dict(case=d['case'],seed=d['seed'],budget=d['budget'],**t,lambda_eb=shrink(t),
                     lambda_eb_history=[shrink(a) for a in d['history']]))
print(json.dumps(out,indent=2,allow_nan=False))
