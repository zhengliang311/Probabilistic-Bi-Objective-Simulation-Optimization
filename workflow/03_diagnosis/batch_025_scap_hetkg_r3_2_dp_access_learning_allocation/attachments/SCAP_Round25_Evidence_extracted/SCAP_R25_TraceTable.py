"""Summarize post-run RZ diagnostics. No optimizer calls."""
import json, math
from pathlib import Path
from statistics import NormalDist,mean
def observations():
    data={}
    for seed in (100,102,104):
        d=json.loads(Path(f'rztrace_{seed}.json').read_bytes())
        row=json.loads(Path(f'rows25/c64_1_Full_{seed}.json').read_bytes())
        assert len(d['states'])==row['plans'] and d['unique']==row['unique'] and d['G_axes']==row['axes'][2]
        assert d['odds']==row['odds'] and d['splits']==row['splits']
        assert all(sum(h['h']==q['chosen'] for h in q['menu'])==1 for q in d['states'])
        late=[q for q in d['states'] if q['t']>=100]
        def calc(t):
            states=[q for q in d['states'] if q['t']>=t]
            left=[(q,h) for q in states for h in q['menu'] if h['left']]
            return dict(t=t,steps=len(states),nominated=sum(any(h['left'] for h in q['menu']) for q in states),
                        any_positive=sum(any(h['left'] and h['kg']>1e-12 for h in q['menu']) for q in states),
                        chosen=sum(q['chosen']==h['h'] for q,h in left),
                        pairs=sum(q['chosen']==h['h'] and h['cost']==2 for q,h in left))
        def site(i):
            x=next(s for s in d['sites'] if s['i']==i)
            m=[(q,h) for q in late for h in q['menu'] if h['id']==i]
            z=x['x']
            ceiling=.5985213358470349+.78*max(.5-2.25*sum(z[1:])/100,0)/.974393 if z[0]==0 else None
            return dict(**x,late_slate=sum(i in q['left_slate'] for q in late),
                        late_priced_steps=sum(any(h['id']==i for h in q['menu']) for q in late),
                        late_chosen=sum(q['chosen']==h['h'] for q,h in m),ceiling_with_best_right=ceiling)
        ids={100:[18,44,47],102:[18,52],104:[23,35,37]}[seed]
        data[seed]=dict(max_menu=max(len(q['menu']) for q in d['states']),
                        partition=[calc(t) for t in (30,100,200)],sites=[site(i) for i in ids])
    return data
if __name__=='__main__':
    result=observations()
    z=NormalDist()
    prob=z.cdf((z.inv_cdf(.24025)-z.inv_cdf(.75)*math.sqrt(.9))/math.sqrt(.1))
    print(json.dumps(dict(states=result,crossing_example=prob,no_crossing_in_32_pairs=(1-2*prob)**32,
                          direct_fixed_n_upper=1-.05**(1/19),p0=.95**19),indent=2))
