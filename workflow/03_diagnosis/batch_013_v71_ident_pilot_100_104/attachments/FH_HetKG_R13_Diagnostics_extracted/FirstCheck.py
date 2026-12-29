"""Second objective sign at a Full root. Exploratory. Different local trajectories than Slurm."""
from pathlib import Path
import json
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
P=Path(__file__).resolve().parent
g=np.array([1.,1/3,-1/3,-1.])
def group(x,k):
    a=[j for j in x if j['bins'][0]==k]
    return [len(a),sum(j['sign'][1] for j in a)]
def arrays(rows):
    # Continued draws only. Forecast offsets are the original Full conditional bin probabilities.
    rows=[z for z in rows if z['num']>1]
    with np.errstate(divide='ignore'):
        offset=np.log(np.array([z['nextprobs'] for z in rows]))
    x=np.array([[1.,g[j['bins'][0]],2*j['sign'][1]-1] for j in rows])
    y=np.array([z['bins'][1] for z in rows])
    return offset,x,y
def loss(par,data):
    a,x,y=data
    logits=a+(x[:,:len(par)]@par)[:,None]*g
    return float(np.sum(logsumexp(logits,axis=1)-logits[np.arange(len(x)),y]))
def fit(train,k):
    def obj(w):
        a,x,y=train
        Z=a+(x[:,:k]@w)[:,None]*g
        p=np.exp(Z-logsumexp(Z,axis=1)[:,None])
        return loss(w,train)+w@w/2,x[:,:k].T@(p@g-g[y])+w
    res=minimize(obj,np.zeros(k),jac=True,method='BFGS')
    assert np.max(abs(res.jac)) < 1e-4
    return res.x
def evaluate(sets):
    out=[]
    for i in range(5):
        train=arrays([z for k,rows in enumerate(sets) if k!=i for z in rows])
        test=arrays(sets[i])
        a,b=fit(train,2),fit(train,3)
        out.append(dict(n=len(test[2]),gain=loss(a,test)-loss(b,test),coef=float(b[-1])))
    return out
summary={}
for case in ('ED','MG','RZ'):
    datas=[json.loads((P/f'draw/{case}_{i}.json').read_text()) for i in range(100,105)]
    sets=[[j for j in d['rows'] if 'sign' in j] for d in datas]
    def reports(k):
        rows=[j for X in sets for j in X if j['kind']==k or k=='all']
        return dict(n=len(rows),sign_pos_n_by_bin=[group(rows,i) for i in range(4)],
                    obs_bad=sum(j['bins'][0]==0 for j in rows),pred_bad=sum(j['probs'][0] for j in rows),
                    centered=sum((2*j['sign'][1]-1)*(g[j['bins'][0]]-np.dot(g,j['probs'])) for j in rows)/len(rows))
    ev=evaluate(sets)
    d=dict(seed_order=[100,101,102,103,104],unique=[u['unique'] for u in datas],
           local_episode_count=[len(u['rows']) for u in datas],
           initial_audit=[],follow=[],paid=[],calibration={k:reports(k) for k in ('all','open','replicate')},
           second_bin_loo=ev,loo_nats_per_draw=sum(r['gain'] for r in ev)/sum(r['n'] for r in ev),
           support_failures=sum(z['support'] for z in datas),interruptions=sum(z['interrupt'] for z in datas))
    for r in datas:
        d['follow'].append(sum(j['num']-1 for j in r['rows'] if j['kind']=='open'))
        d['paid'].append(sum(j['num'] for j in r['rows'] if j['kind']=='replicate'))
        d['initial_audit'].append(800-r['unique']-d['follow'][-1]-d['paid'][-1])
    summary[case]=d
print(json.dumps(summary,indent=2,allow_nan=False))

