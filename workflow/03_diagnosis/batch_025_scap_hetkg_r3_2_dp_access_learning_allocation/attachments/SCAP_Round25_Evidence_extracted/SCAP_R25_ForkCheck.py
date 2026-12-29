"""Replay 12 fork prefixes and compare the value DP on all actions and depths.
Run from this evidence folder with SCAP_ROOT set to the fd00c45 checkout.
"""
import inspect, json
from pathlib import Path
from Replay25 import D, C
import numpy as np
def replay():
    D.FORKS=Path(__file__).resolve().parent/'r24'
    # Replace the observational subset only. Recompute all action values.
    s=inspect.getsource(D.fork)
    assert s.count("if actions[0] in (el,er):")==1
    code=s.replace("if actions[0] in (el,er):","if True:")
    scope=vars(D).copy()
    exec(compile(code,"all_fork_actions","exec"),scope)
    table=json.loads(D.OUTPUT.read_bytes())["forks"]
    data=[]
    for ref in table:
        task=tuple(ref[k] for k in ('cell','seed','contrast'))
        assert task[1] in range(100,105)
        x=scope["fork"](task)
        assert x['match'] and x['m']==ref['m']
        err=max(abs(y[k]-z[k]) for y,z in zip(x["actions"],ref["actions"],strict=True) for k in ('KG1','KG4'))
        data.append(dict(task=task,m=x['m'],step=x['t'],n=len(x['actions']),compared=x['draw_checks'],
                         dp_error=float(x['max_kg_draw_error']),max_change_from_ledger=float(err)))
    assert len(data)==12 and sum(d['compared'] for d in data)==772*2*64
    return dict(forks=data,unit=D.unit())
if __name__=='__main__':print(json.dumps(replay(),default=lambda x:x.tolist(),indent=1))
