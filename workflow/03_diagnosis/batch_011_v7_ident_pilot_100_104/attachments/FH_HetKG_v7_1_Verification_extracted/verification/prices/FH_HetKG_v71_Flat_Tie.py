"""Two-job numerical witness for v7. Run python -B FH_HetKG_v71_Flat_Tie.py /path/to/repo.
All probabilities are strictly positive and each category row sums to one
in exact arithmetic. Machine precision can affect which tied job wins.
"""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
import s_hetmoo_v7.allocation_v7 as a
h=8
p=np.array([0.41017708811556275, 0.022901538930974775,
            0.12270418494156043, 0.44421718801190213])
q=.25*3**(1/7.5)
tab=a.count_tables(a.COUNT_GRIDS[h],np.log(np.full((2,2),.5)),
  np.log(np.array([[p,p],[[q,*np.full(3,(1-q)/3)],np.full(4,.25)]])),
  np.array([[True,False],[True,False]]),np.full((2,2,2),.5),np.empty((0,2)),
  np.full(2,-1),np.array([True,False]))
assert not tab.G[0].any() and not tab.G[1,0:8].any() and tab.G[1,8]>0
result={}
for H in (8,16):
    value,b,minus,upper,logs=a._portfolio_data(tab,H)
    V,hi,stops,logq=a.stopping_values(tab,H,minus,upper,logs)
    j=0
    W=tab.L[j].copy()
    cstop=np.ones(len(W),bool)
    for layer in tab.grid.layers[-2:0:-1]:
        c=H-tab.grid.t[layer]
        delta=minus[j,c]-minus[j,c-1]
        cont=(tab.P[j,layer]*W[tab.grid.CHILD[layer]]).sum(1)-delta
        cstop[layer]=W[layer]>=cont
        W[layer]=np.maximum(W[layer],cont)
    assert cstop.all()
    plan=a.stopping_plan(tab,H)
    result[H]={'static':value,'Q':V.tolist(),'arm_zero_outside':minus[0,H-8:H].tolist(),
      'Ulp_gap':(V[0]-V[1])/np.spacing(value),'v7_choice':int(plan.job),
      'v7_arm_zero_stop_after_one':stops[0,tab.grid.CHILD[0]].tolist(),
      'centered_arm_zero_stop_after_one':cstop[tab.grid.CHILD[0]].tolist(),
      'static_deletion_choice':int(a.stopping_plan(tab,H,'commit').job)}
print(json.dumps(result,indent=2))
