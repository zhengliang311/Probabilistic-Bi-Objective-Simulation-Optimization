"""Durable reservation before an irreversible simulator attempt."""
import json, os
from pathlib import Path


def atomic_json(path, value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)


class AttemptJournal:
    def __init__(self,path,domain_keys=None):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.domain_keys=domain_keys
        self.reserved={}; self.completed={}; self.failed={}
        if self.path.exists():
            for line in self.path.read_text(encoding='utf-8').splitlines():
                r=json.loads(line); key=tuple(r['key'])
                if r['state']=='reserved':
                    if key in self.reserved: raise ValueError('Duplicate reservation')
                    self.reserved[key]=r
                elif r['state']=='completed':
                    if key not in self.reserved or key in self.completed or key in self.failed:
                        raise ValueError('Invalid completion')
                    self.completed[key]=r
                elif r['state']=='failed':
                    if key not in self.reserved or key in self.completed or key in self.failed:
                        raise ValueError('Invalid failure')
                    self.failed[key]=r
                else: raise ValueError('Unknown journal state')
            # Do not repeat a call whose physical completion cannot be established.
            for key in self.reserved.keys()-self.completed.keys()-self.failed.keys():
                r={'state':'failed','key':list(key),'reason':'unknown_completion_after_interruption'}
                self._append(r); self.failed[key]=r

    def _append(self,value):
        with self.path.open('a',encoding='utf-8') as f:
            f.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())

    def attempt(self,index,key,prediction,simulate):
        import numbers
        if not isinstance(index,numbers.Integral) or isinstance(index,bool) or index<0:
            raise ValueError('Index must be a nonnegative integer')
        key=tuple(key)
        if not key or any(not isinstance(k,numbers.Integral) or isinstance(k,bool) for k in key):
            raise ValueError('Exact design coordinates must be integers without rounding')
        key=tuple(int(k) for k in key)
        if self.domain_keys is not None:
            if index>=len(self.domain_keys) or key!=tuple(self.domain_keys[index]):
                raise ValueError('Design key and domain index disagree')
        if self.reserved and len(key)!=len(next(iter(self.reserved))):
            raise ValueError('Design dimension changed')
        if key in self.reserved: raise ValueError('Repeated exact key')
        r={'state':'reserved','attempt':len(self.reserved)+1,'index':int(index),'key':list(key),'pre_response_prediction':prediction}
        self._append(r);self.reserved[key]=r
        try:
            response=float(simulate(int(index)))
            import math
            if not math.isfinite(response): raise ValueError('Non-finite raw response')
        except Exception as error:
            r={'state':'failed','key':list(key),'reason':type(error).__name__}
            self._append(r);self.failed[key]=r
            raise
        r={'state':'completed','key':list(key),'index':int(index),'response':response}
        self._append(r);self.completed[key]=r
        return response
