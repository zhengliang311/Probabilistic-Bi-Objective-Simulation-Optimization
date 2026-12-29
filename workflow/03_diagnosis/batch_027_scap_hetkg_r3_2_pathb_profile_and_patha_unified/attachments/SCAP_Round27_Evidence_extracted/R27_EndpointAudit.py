"""Reproduce only the five already scored A1a histories and observe depth-specific decisions."""
import os,sys,json,gzip
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from hashlib import sha256
from collections import Counter
from statistics import mean
ROOT=Path(os.environ.get('SCAP_ROOT','R27')).resolve()
BATCH=ROOT/'workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified'
sys.path.insert(0,str(BATCH/'exp_patha_unified'))
import run_patha_falsification as A
from scipy.special import ndtr,ndtri
import numpy as np
def pack(x):return json.dumps(x,default=lambda q:q.tolist(),allow_nan=False,separators=(',',':'))
def one(t):
    assert t in A.ED and t[1]==5 and t[2]=='Full' and 100<=t[3]<=104
    r=A.A.config(A.ARM)
    stats=A.observe(r)
    pclass=r['Policy'].choose.__globals__['Plan']
    compare,depth,kg=pclass.compare,pclass.depth,pclass.kg
    states=[];counts=Counter(); extra={}
    def d(self,i,H):
        k=depth(self,i,H)
        all_k=np.arange(1,H//2+1)[:,None]
        M,L=self.M[i,i],self.L[i,i]
        v=M/(1+2*all_k*M/self.noise[i])+self.t[i]**2*L/(1+all_k*L/2)
        quant=ndtri(np.arange(1,64)/64)
        u=ndtr((np.sqrt((self.K_plan[i,i]-v).clip(0))*quant-self.g[i])/np.sqrt(v))
        lo=(self.prize-4*np.prod((1-self.f[i]).clip(0))*(1-u)).clip(0).sum(1)/all_k[:,0]
        flag=bool(lo.max()<=0)
        assert k==(H//2 if flag else int(lo.argmax())+1)
        states[-1].update(b=self.m+i,k=k,no_bound=flag)
        return k
    def price(self,seq,z):
        val=kg(self,seq,z)
        states[-1]['priced'].append([seq[0],sum(1+h//self.m for h in seq)])
        return val
    def observed(self,plan,rng,X,H):
        q=dict(H=H,greedy=plan[0],priced=[],m=self.m)
        states.append(q)
        h,scores=compare(self,plan,rng,X,H)
        b=q.get('b',-1)
        k=q.get('k',0)
        # Only b is allowed to have more than one distinct priced prefix. Its shortest comes first.
        sequence=[]
        for j,(a,cost) in enumerate(q.pop('priced')):
            assert cost==H
            mult=k if any(y[0]==a for y in sequence) else 1
            if mult>1:assert a==b
            sequence.append((a,mult,scores[j],bool(self.paid[a%self.m])))
        assert len(sequence)==len(scores)
        if b!=-1:assert [v[1] for v in sequence if v[0]==b]==sorted({1,k})
        def pick(ss):
            top=max(y[2] for y in ss)
            return next(y for y in ss if y[2]>=top-1e-12)
        winner=pick(sequence)
        without=pick([y for y in sequence if y[1]==1])
        assert winner[0]==h
        q.update(ordered=sequence,winner=h,won_depth=winner[1],without_long=without[0])
        if b!=-1:
            group='zero' if q['no_bound'] else 'positive_end' if k==H//2 else 'positive_interior'
            counts[group]+=1
            counts[group+'_b_first']+=int(h==b)
            counts[group+'_long_winner']+=int(winner[1]>1)
            counts[group+'_change']+=int(h!=without[0])
            counts[group+'_fresh_displaced']+=int(h!=without[0] and not without[3])
            counts[group+'_k1only']+=int(k==1)
        return h,scores
    pclass.depth,pclass.kg,pclass.compare=d,price,observed
    optimize=r['optimize']
    def record(*args):
        out=optimize(*args)
        extra['actions']=[[x['x'],x['cost']] for x in out['actions']]
        x=np.asarray(out['recommended_x'],int).reshape(-1,args[0].dim)
        sites=list(dict.fromkeys(tuple(act['x']) for act in out['actions']))
        p=out['report_inputs'][-1][1]
        # Reuse the registered post-run ED bank only for designs in the final report.
        factory,det,bank=A.B.BANKS[5]
        _,viol,_=factory().evaluate_oos(x,n_oos=1000,seed=bank+t[3])
        extra['reported']=[dict(id=sites.index(tuple(z)),p=p[sites.index(tuple(z))],violation=w) for z,w in zip(x,viol,strict=True)]
        return out
    r['optimize']=record
    row=A.R.measured(t,None,r,A.SHA,stats)
    assert len(states)==row['decisions'] and row['zero_bound_fallbacks']==counts['zero']
    assert sha256(pack(extra['actions']).encode('ascii')).hexdigest()==row['action_seq_sha256']
    return dict(row=row,trace=states,counts=counts,**extra)
if __name__=='__main__':
    assert A.A.P is A.P and len(A.ED)==5
    meta=A.R.metadata(A.ARM,A.A.sources,A.SHA)
    iv,smoke=A.preflight()
    saved=json.loads(A.RESULTS.read_bytes())
    ledger={r['seed']:r for r in saved['runs']}
    assert saved['stage_a1a_passed']==False and not saved['stage_a1b_executed'] and not saved['stage_a2_executed']
    profiles=[];merged=Counter()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for f in as_completed([pool.submit(one,t) for t in A.ED]):
            v=f.result()
            row=v['row']
            orig=ledger[row['seed']]
            v['matches_committed_actions']=row['action_seq_sha256']==orig['action_seq_sha256']
            print(row['seed'],row['u_cov'],v['matches_committed_actions'],v['counts'],flush=True)
            profiles.append(v)
            merged.update(v['counts'])
    profiles.sort(key=lambda v:v['row']['seed'])
    out=dict(meta=meta,fixed=iv,smoke=smoke,profiles=profiles,counts=merged,mean=mean(v['row']['u_cov'] for v in profiles))
    print(merged,out['mean'])
    with gzip.open('R27_Linux_A1a.json.gz','wt') as f:f.write(pack(out))
