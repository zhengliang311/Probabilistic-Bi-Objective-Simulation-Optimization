"""Independent Round 2 delta checks. Python 3.10+, NumPy and SciPy.
Run python -B OR_83ab46d_Round2_Checks.py [TRUSTED_REPOSITORY_ROOT].
With no path only the synthetic mathematical checks run. With a path, also
check the pinned 83ab46d summaries and execute the pinned Python coverage
optimizer. No simulator calls, no model fitting, no writes to the checkout.
The separate Round 1 script checks the general DP and stored rank/Fieller results.
"""
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path
from math import pi, sqrt, exp, fsum
import argparse, json, sys
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri

c = Q(3,4)
beta = 1-c

def subsets(indices):
    return (s for n in range(len(indices)+1) for s in combinations(indices,n))

def grid(f, s):
    """Return exact area and coverer list at each nonempty rectangular cell."""
    x,y = [sorted({1, *(f[i][o] for i in s)}) for o in (0,1)]
    for a,b in zip(x,x[1:]):
        for u,v in zip(y,y[1:]):
            covers = tuple(i for i in s if f[i][0]<=a and f[i][1]<=u)
            if covers:
                yield (b-a)*(v-u), covers

def chains(f, ids):
    for s in subsets(ids):
        order=tuple(sorted(s,key=lambda i:f[i][0]))
        if all(f[i][0]<f[j][0] and f[i][1]>f[j][1] for i,j in zip(order,order[1:])):
            yield order

def price(cells,p,gamma):
    return sum(area*((1+gamma[len(t)-1])*max(p[i] for i in t)-gamma[len(t)-1])
               for area,t in cells)

def scores(cells,p,b=beta):
    w=neut=l2=v=0
    for area,t in cells:
        full=max(p[i] for i in t)
        two=max(p[i] for i in t[-2:])
        q=(full-(1-b))/b
        q2=(two-(1-b))/b
        w+=q*area
        neut+=q2*area
        l2+=(two if len(t)>1 else q2)*area
        v+=(full if len(t)>1 else q)*area
    return (w,neut,l2,v)

def charges():
    for k in range(2,9):
        eps=Q(1,100*k)
        side=Q(1,2)-(k-1)*eps
        f=[(Q(1,2)+i*eps,Q(1,2)+(k-1-i)*eps) for i in range(k)]
        cells={s:list(grid(f,s)) for s in chains(f,range(k))}
        # A first discount, and, for k>=3, a descent after a surcharge.
        for g in [[3]*(k-1)+[1]]+([[3]+[11]*(k-2)+[7]] if k>2 else []):
            old=Q(9,10) if g[-1]==1 else 1-eps**3
            p=[old]*(k-1)+[c]
            val={s:price(z,p,g) for s,z in cells.items()}
            before=max(v for s,v in val.items() if k-1 not in s)
            after=max(val.values())
            assert before==val[tuple(range(k-1))]
            inc=sum(a*(g[len(t)-2]-g[len(t)-1]) for a,t in cells[tuple(range(k))]
                    if k-1 in t and len(t)>1)
            assert after-before>=val[tuple(range(k))]-before==(1-old)*inc>0
            if g[-1]==1:
                assert after-before==2*(1-old)*side**2
                # Algebraic half jump only. Convergence uses the paper proof.
                assert (before+after)/2-after==-(1-old)*side**2
    # Include negative coordinates, tied axes and empty rectangles.
    f=[(-1,Q(1,2)),(0,Q(1,4)),(0,0),(Q(1,2),0),(1,-1)]
    keys=[i for i,(x,y) in enumerate(f) if x<1 and y<1]
    family={s:list(grid(f,s)) for s in chains(f,keys)}
    tests=0
    for p in product([0,c,Q(7,8),1],repeat=len(f)):
        for g in ([3]*5,[3,4,9,12,14]):
            val={s:price(z,p,g) for s,z in family.items()}
            for s,v in val.items():
                assert v<=val[tuple(i for i in s if p[i]>=c)]
            tests+=1
        for s,z in family.items():
            for b in (Q(1,4),Q(1,2),Q(1)):
                if any(p[i]<1-b for i in s):
                    continue
                w,n,l,v=scores(z,p,b)
                assert w>=n and v-l==b*(w-n) and v-w==l-n-(1-b)*(w-n)
    print("First discounts 7, descents after a surcharge 6, monotonicity cases",tests)

def examples():
    f=[(Q(1,10),)*2,(Q(1,5),)*2]
    w=lambda s:scores(grid(f,s),[Q(19,25),1])[0]
    assert max(map(w,chains(f,range(2))))==Q(64,100)
    assert max(map(w,subsets(range(2))))==Q(6468,10000)
    f=[(0,Q(1,2)),(Q(1,2),Q(2,5)),(Q(3,4),Q(3,10))]
    tab={s:scores(grid(f,s),[1,c,c]) for s in chains(f,range(3))}
    vmax=max(t[2] for t in tab.values())
    assert {n for w,n,l,v in tab.values() if l==vmax}=={Q(1,2)}
    assert max(a[0] for a in tab.values())==Q(1,2)
    w,n,l,v=tab[(0,1,2)]
    assert w-n==Q(1,8) and l<w
    f=[(0,Q(1,2)),(Q(1,2),0),(0,0)]
    tab={s:scores(grid(f,s),[c,c,Q(51,64)]) for s in chains(f,range(3))}
    assert max(t[2] for t in tab.values())==Q(3,16)
    assert {n for w,n,l,v in tab.values() if l==Q(3,16)}=={Q(0),Q(3,16)}
    def moving(x):
        f=[(Q(1,5),Q(1,5)),(Q(1,5)-x,Q(1,2))]
        return max(scores(grid(f,s),[Q(7,8),1])[0] for s in chains(f,range(2)))
    for e in (Q(1,1000),Q(1,100),Q(49,1000)):
        assert (moving(3*e)+moving(-e))/2-moving(e)==Q(-3,50)
    print("Family mismatch, arbitrary-report bound, witness tie, moving geometry reproduced")

def gaussian():
    count=0
    for p,a in product([.01,.25,.5,.75,.99],[-.99,-.4,-.0001,0,.0001,.4,.99]):
        sd=sqrt(1-a*a)
        def integrand(z):
            return abs(ndtr((ndtri(p)+a*z)/sd)-p)*exp(-z*z/2)/sqrt(2*pi)
        cut=-ndtri(p)*a/(1+sd)
        val=quad(integrand,-12,12,points=[cut],epsabs=1e-13)[0]
        assert val<=sqrt(2)*abs(a)/(pi*sd)+1e-12
        count+=1
    print("Gaussian bound probes",count)

def saved(folder):
    def read(name):
        return json.loads((folder/(name+".json")).read_text(encoding="utf8"))
    s=read("attribution_mg")
    level=next(k for k in s["levels"] if k["samples_per_scramble"]==1024)
    raw=level["raw"]
    g={k:fsum(v)*1e6/len(v) for k,v in raw.items()}
    dv={k:g[k+"_226"]-g[k+"_1755"] for k in ("leg","locked","neu","w")}
    base={k:v*1e6 for k,v in s["pre_state"].items()}
    offset=(base["leg"]-base["locked"])/2
    m=dv["leg"]-dv["locked"]
    share=m/(dv["leg"]-dv["w"])
    assert round(100*share,2)==98.91
    u0=base["w"]-base["locked"]
    ua=u0+g["w_226"]-g["locked_226"]
    ub=u0+2*(g["w_1755"]-g["locked_1755"])
    lo,hi=-(ub+u0)/2,ua
    r=(m-.75*hi,m-.75*lo)
    w=(dv["locked"]+lo,dv["locked"]+hi)
    assert 301.11<r[0]<301.12 and r[1]<578.73 and r[0]/dv["leg"]>.796
    assert -247.32<w[0]<0 and 122.83<w[1]<122.84
    assert abs(g["pair_226"]-g["cluster_226"])<1e-8
    print("Contrast x 1e6",dv,"ban",dv["leg"]-g["pair_226"])
    print("Post, baseline, movement, fraction",-m-offset,offset,-m,share)
    print("U0, UA, UB, R interval, locked W interval, minimum fraction",u0,ua,ub,r,w,r[0]/dv["leg"])
    sel=read("terminal_selectors")["snapshots"]
    mg=next(i["selectors"] for i in sel if i["problem"]=="Microgrid-BESS-24" and i["fraction"]==.25)
    assert mg["l2"]["indices"]==[207,205,128,209]
    assert abs(mg["l2"]["l2"]*1e6-base["leg"])<1e-9
    d0=mg["l2"]["w"]*1e6-base["locked"]
    low,high=-(ub+d0)/2,ua-d0/2
    print("Conditional on the same pre-witness, d0, R and W",d0,
          (m-.75*high,m-.75*low),(dv["locked"]+low,dv["locked"]+high))
    ed=next(i["selectors"] for i in sel if i["problem"]=="ED-Staff-24" and i["fraction"]==0)
    assert set(ed["w"]["indices"])-set(ed["mean_pareto"]["indices"])=={25}
    assert ed["w"]["dominated_indices"]==[25]
    print("ED replacement supports a marginal lower bound",ed["w"]["w"]-ed["mean_pareto"]["w"])
    rows=read("shetkg_prod")["cells"]
    for i in rows:
        if i["problem"]=="ED-Staff-24" and i["method"]=="BoTorch-qLogNEHVI":
            h=i["hv_mean"]/2.325
            e=(h-i["u_excl_mean"])/3
            b=i["redundancy_bonus_mean"]/3
            print("Crossing",i["budget"],e/(h+e),(e+b)/(h+e+b))
        if i["problem"]=="Microgrid-BESS-24" and i["budget"]==500 and i["method"] in ["SHetKG","MORBO-c"]:
            assert i["u_excl_mean"]>0>i["u_cov_mean"]
            print("Microgrid 500",i["method"],i["u_excl_mean"],i["u_cov_mean"])

def prior(root):
    import csv
    from math import log,log1p
    base=root.parent if root.name=="s_hetmoo_2026" else root
    logs=base/"workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/hpc_stageA0_p6_outputs"
    if not logs.is_dir():
        raise FileNotFoundError("Need full repository including workflow/03_diagnosis")
    mg=json.loads((logs/"A0_3b_merged_MG_B800.json").read_text())
    rows=[s["levels"][-1] for s in mg["fractions"]]
    assert len(rows)==5 and all(x["samples_per_scramble"]==1024 for x in rows)
    assert (rows[1]["best"]["site"],rows[1]["best"]["b"])==(226,1)
    assert (rows[1]["chosen"]["site"],rows[1]["chosen"]["b"])==(1755,2)
    loss=[r["best"]["gain"]-r["chosen"]["gain"] for r in rows]
    tot=fsum(loss)
    pct=[100*tot/fsum(max(0,x["best"]["gain"]) for x in rows),
         100*loss[1]/rows[1]["best"]["gain"],100*loss[1]/tot]
    assert [round(x,2) for x in pct]==[10.20,50.79,89.87]
    print("Legacy pooled gap, selected gap, share of summed loss, percent",pct)
    nt=ns=0
    for name in ["MG","RZ","ED"]:
        h=(logs/("A0_3b_snap_"+name+"_B800.jsonl")).read_text()
        d=next(r["A11"] for r in map(json.loads,h.splitlines()) if "A11" in r)
        nt+=d["n_tail_fits"]
        ns+=d["n_seq_explore"]+d["n_seq_rep"]
        assert d["fit_nonconverged_count"]==0
        g,t,m=[d["expert_logloss_"+k] for k in ["G","T","agg"]]
        assert abs(m-(min(g,t)+log(2)-log1p(exp(-abs(t-g)))))<1e-10
        print("D.1",name,g,t,m,t-g)
    assert (nt,ns)==(2301,2298)
    days={"oos":{},"train":{}}
    with (root/"data/caiso_2024/caiso_2024_hourly_sp15.csv").open() as file:
        for row in csv.DictReader(file):
            bucket=days[row["split"]].setdefault(int(row["day_index"]),[])
            bucket.append(int(row["hour"]))
    for key,start in [("train",0),("oos",1)]:
        assert set(days[key])==set(range(start,366,2))
        assert all(sorted(hours)==list(range(24)) for hours in days[key].values())
    print("Total fits, forecasts, train days, OOS days",nt,ns,len(days["train"]),len(days["oos"]))

def binary(root):
    sys.path.insert(0,str(root/"s_hetmoo_cov"))
    import coverage_dp as dp
    assert 1-2**-54==1 and 1-np.nextafter(2**-54,1.)<1
    for b in (1e-16,1e-17,1e-6,.25):
        print("beta, c, unit W",b,1-b,dp.solve_coverage_all_deletions([[0.,0.]],[1.],b).value)
    v=dp.realized_utilities([[0.,.1],[.7,0.]],[False,True],1e-6)
    print("zero shared area, reported bonus",v.b_ge2,float(v.redundancy_bonus))
    rng=np.random.default_rng(1704)
    err=[]
    for trial in range(50):
        n=rng.integers(3,10)
        f=rng.integers(0,10,(n,2))
        if trial%4==0:
            f=np.column_stack((np.arange(n),np.arange(n)[::-1]))
        q=rng.integers(0,9,n)
        sol=dp.solve_coverage_all_deletions(f/10,.75+q/32)
        # Integer area calculation scaled to the reference corner (10,10).
        point=[(Q(int(x),10),Q(int(y),10)) for x,y in f]
        vals={s:sum(a*max(int(q[i]) for i in t)/8 for a,t in grid(point,s))
              for s in chains(point,range(n))}
        for i,j in combinations(range(n),2):
            exact=max(v for s,v in vals.items() if i not in s or j not in s)
            err.append(abs(dp.forbid_pair_value(sol,i,j)-float(exact)))
    assert len(err)==871 and max(err)<1e-12
    print("Pair queries, nonidentical, max absolute error",len(err),sum(x!=0 for x in err),max(err))

if __name__=="__main__":
    if not __debug__:
        raise ValueError("Enable Python assertions")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",nargs="?",type=Path)
    root=ap.parse_args().root
    charges()
    examples()
    gaussian()
    if root:
        if (root/"s_hetmoo_2026").is_dir():
            root=root/"s_hetmoo_2026"
        saved(root/"s_hetmoo_cov/verification")
        prior(root)
        binary(root)
