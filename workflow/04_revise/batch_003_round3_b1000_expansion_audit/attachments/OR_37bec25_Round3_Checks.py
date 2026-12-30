"""Independent checks for the anonymous Round 3 paper. No simulator or network access.
Run   python OR_37bec25_Round3_Checks.py INPUT_DIR [--pin VERIFICATION_DIR]
INPUT_DIR holds one paper_full_textonly*.txt and MERGE_CERTIFICATE_B1000.json.
Use --pin with s_hetmoo_2026/s_hetmoo_cov/verification at revision 37bec25.
Requires numpy, scipy. Optional PyMuPDF for the main PDF. Use default assertions.
Validates display consistency and selected historical summaries. It cannot recover
missing B1000 draws, paired tests, empirical outcomes, or failure mechanisms.
"""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import math
import re

import numpy as np
from scipy.optimize import linprog
from scipy.stats import t

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("inputs", type=Path)
parser.add_argument("--pin", type=Path)
parser.add_argument("--oracles",action="store_true",help="Also run local Python DPs from the trusted pinned checkout. Requires --pin.")
args = parser.parse_args()
assert __debug__, "Enable Python assertions."
src, = args.inputs.glob("paper_full_textonly*.txt")
ledger = args.inputs / "MERGE_CERTIFICATE_B1000.json"
s = src.read_text(encoding="utf-8-sig")
j = json.loads(ledger.read_bytes())
for path in (src, ledger):
    print(path.name, sha256(path.read_bytes()).hexdigest())

def table(name):
    return s.split("BEGIN INPUT: tables/" + name + " =====")[1].split("% ===== END INPUT")[0].splitlines()

def parts(row):
    return row.strip().rstrip("\\").strip().split(" & ")

def decimals(row):
    return [float(x) for x in re.findall(r"[+-]?\d+\.\d+", row)]

ed, mg, rz = "ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2"
budgets = 300, 500, 800, 1000
pops = "shetkg_prod", "fh_dev", "v72_mech"
a,b,c = [j[x] for x in pops]
assert j["complete"] and sum(u["n_runs"] for u in [a,b,c]) == j["total_saved_reports"] == 3700
assert [u["n_cells"] for u in [a,b,c]] == [94,266,99]
assert [u["archived_cells_checked"] for u in [a,b,c]] == [72,226,66]
assert [u["n_contrasts"] for u in [a,b]] == [40,100]
assert all(u["archived_max_drift"] == 0 for u in [a,b,c])
assert all(u["max_stored_error"] == 0 for u in [b,c])
assert not a["incomplete_cells"] and not c["incomplete_cells"]
for row,count in zip((a,b,c),(20,5,5)):
    missing = sum(len(w["missing_seeds"]) for w in row["incomplete_cells"])
    assert row["n_cells"]*count-missing == row["n_runs"]
assert {(w["problem"],w["budget"],w["method"]): sorted(set(range(100,105))-set(w["missing_seeds"]))
        for w in b["incomplete_cells"]} == {(ed,800,"FH-HetKG-Unrep"):[101,102,103,104],
                                          (ed,1000,"FH-HetKG-Unrep"):[101]}
assert j["terminal_selectors"] == {"n_snapshots":30,"budgets":[800,1000]}
print("Merge totals OK. Zero drift/error are declarations. No per-report rows or stored-score counts.")

# Study 1. Joint feasibility of rounded means, differences and removal ratios.
panels = [[],[],[]]
for row in table("tab3_mg_intervention"):
    if r"\textbf{Panel " in row:
        panel = panels["ABC".index(row.split("Panel ")[1][0])]
    if len(parts(row))==6 and decimals(row):
        panel.append(decimals(row))
old,B,C = panels
assert list(map(len,panels)) == [5,4,4]
for block in panels:
    for x,y,d,*_ in block:
        assert abs(x-y-d)<=.01500001
basis = np.eye(14)
ma,mb,mc = basis[:4],basis[4:8],basis[8:12]
M, rhs = [], []
def rounded(v, value):
    M.extend([v,-v])
    rhs.extend([value+.005,.005-value])
for row1,row2,x,y,z in zip(B,C,ma,mb,mc):
    for vec,val in zip([x,y,x-y,z,y,z-y],row1[:3]+row2[:3]):
        rounded(vec,val)
for delta,row in zip((ma-mb)[1:],B[1:]):
    pct = row[4]
    M.extend([delta-(1-(pct-.005)/100)*(ma-mb)[0], -delta+(1-(pct+.005)/100)*(ma-mb)[0]])
    rhs.extend([0.,0.])
baseline = (basis[12]-basis[13])*3/8
net = (ma-mb)[1]-(ma-mb)[0]
for u,v in [(basis[12],5564.23),(basis[13],3889.18),(baseline,628.14),
            (net-baseline,-691.75),(net,-63.61),(mc[1]-mc[0],101.51)]:
    rounded(u,v)
lp = linprog(np.r_[np.zeros(14),-1],A_ub=np.column_stack([M,np.ones(len(M))]),
             b_ub=rhs,bounds=(None,None))
assert lp.success and lp.x[-1]>0
print("Table 3 B/C jointly rounding-compatible. No QMC rerun. Contrast coefficients",
      [1/y-1/x for x,y in [(1,2),(2,8),(1,8)]])
print("Solves per full menu", [n*16*1024 for n in (5337,7264)],
      "full-mean loss illustration",100*(1-23.62/97.81))
print("EC C.2 old horizon list present",r"b \in \{1, 2, 4\}" in s.split(r"\label{sec:alg_study1}")[1].split(r"\end{enumerate}")[0])

# All printed production scores, rates and paired contrasts.
primary = ("SHetKG","BoTorch-qLogNEHVI","SAASBO-cMOO","MORBO-c","hetGP-cParEGO","SK-MOO-MOCBA")
def scores(name,p=None):
    out={}
    for row in table(name):
        if r"\textbf{Panel " in row:
            p = ed if ed in row else mg
        cols=parts(row)
        if len(cols)!=7 or not cols[1].isdigit():
            continue
        key = p,int(cols[1]),cols[0]
        assert key not in out
        vals=decimals(row)
        cv,ue,uc,bonus,peak,rate=vals
        assert abs(ue-uc-bonus) <= 1.501*(1e-5 if p==ed else 1e-6)
        assert 0<=cv<=1 and peak>=bonus>=0 and 0<=rate<=100 and rate%5==0
        out[key]=vals
    return out
cells={**scores("ec_tab_prod_ed",ed),**scores("ec_tab_prod_mg",mg)}
main=scores("tab4_dual_utility_prod")
assert len(cells)==94 and len(main)==36 and all(cells[k]==v for k,v in main.items())
assert len({m for p,n,m in cells})==14
assert sum(round(v[-1]/5) for (p,n,m),v in cells.items() if m not in primary)==246
changes=[]
for p,totals,cross in [(ed,[43,43,55,53],3),(mg,[52,55,41,49],10)]:
    counts=[]
    for n in budgets:
        row={m:cells[p,n,m] for m in primary}
        count=sum(round(v[-1]/5) for v in row.values())
        k=sum(v[1]>0>v[2] for v in row.values())
        leaders=[max(row,key=lambda m:row[m][i]) for i in (1,2)]
        if leaders[0]!=leaders[1]:
            changes.append((p,n))
        counts.append(k)
        print(p,n,count,"positive /120,",k,"crossings, leaders",*leaders)
        assert count==totals[len(counts)-1]
    assert sum(counts)==cross
assert changes==[(mg,n) for n in (300,500,1000)]
assert all(cells[mg,1000,m][2]<0 for m in primary)
pairs={}
for row in table("ec_tab_contrasts"):
    if r"\textbf{" in row:
        p=ed if ed in row else mg
    cols=parts(row)
    if len(cols)!=5 or not cols[0].isdigit():
        continue
    n,m=int(cols[0]),cols[1]
    vals=[]
    for k in [1,2]:
        delta,ph=re.findall(r"\$([^$]+)\$",cols[k+1])
        delta=float(delta)
        ph=float(re.sub(r"\\times 10\^\{(-\d+)\}",r"e\1",ph))
        vals.extend([delta,ph])
        assert abs(cells[p,n,"SHetKG"][k]-cells[p,n,m][k]-delta)<=(1.051e-5 if p==ed else 1.501e-6)
    assert (vals[0]*vals[2]<0)==("Yes" in cols[-1])
    pairs[p,n,m]=vals
reject=lambda k:{key for key,v in pairs.items() if v[k]<=.05}
flips={key for key,v in pairs.items() if v[0]*v[2]<0}
assert len(pairs)==40 and len(flips)==5 and len(reject(1))==12 and reject(1)==reject(3)
assert all(key[0]==ed for key in reject(1)) and all(key[0]==mg for key in flips)
print("EC D.3 classifications from printed Holm values",len(flips),"flips,",len(reject(1)),"unchanged rejections")
print("Descriptive sensitivity over five missing runs", [(1107+i)/3705 for i in (0,5)])
# h implied by each rounded crossing endpoint and displayed score at lambda=3.
intervals=[(.2354,.4963),(.0533,.2542),(.0659,.2731),(.0248,.2216)]
for n,ends in zip(budgets,intervals):
    bounds=[]
    for u,tau in zip(cells[ed,n,primary[1]][1:3],ends):
        corners=[v*(1-t)/(1-4*t) for t in (tau-.00005,tau+.00005) for v in (u-5e-6,u+5e-6)]
        bounds.append([min(corners),max(corners)])
    lo,hi=max(z[0] for z in bounds),min(z[1] for z in bounds)
    assert lo<=hi
    print("ED BoTorch compatible h range",n,lo,hi)
assert max(x for x,y in intervals)>min(y for x,y in intervals)

# EC D.1, D.2, D.4 and Table 5.
fits=[]
for row in table("ec_tab_prequential"):
    if parts(row)[0] in (ed,mg,rz):
        g,tlt,d,mix=decimals(row)
        assert abs(tlt-g-d)<.000151
        assert abs(mix+np.logaddexp(-g,-tlt)-math.log(2))<.000101
        assert d<0 and parts(row)[6]=="0"
        fits.append(int(parts(row)[5]))
assert sum(fits)==5202 and sum(fits)-len(fits)==5196
def selectors(name):
    ans={}
    for line in table(name):
        if r"\textbf{" in line:
            p,=[label for label in (ed,mg,rz) if label in line]
        if parts(line)[0] in ("800","1000"):
            data=list(map(float,parts(line)))
            ans[p,int(data[0]),data[1]]=data
    return ans
snaps=selectors("ec_tab_selectors_full")
subset=selectors("tab5_terminal_selectors")
assert len(snaps)==30 and len(subset)==13
for key,v in subset.items():
    assert v==[snaps[key][i] for i in [0,1,2,3,4,8,9,11,13,14,16,17]]
for n in [800,1000]:
    xs=[v for (p,u,f),v in snaps.items() if u==n]
    assert all(x[14]>=max(x[4],x[9]) for x in xs)
    print("Selectors",n,"strict vs MP, strict vs L2, size > MP",
          sum(x[14]>x[4] for x in xs),sum(x[14]>x[9] for x in xs),sum(x[13]>x[3] for x in xs))
    print("Incidence MP, L2, W", [[int(sum(x[i+k] for x in xs)) for k in [0,1]] for i in (5,10,15)])
    for f in [.75,.95]:
        x=snaps[mg,n,f]
        print("MG multiple",n,f,x[14]/x[4])
print("Larger portfolios vs MP",sum(x[13]>x[3] for x in snaps.values()))
x=snaps[rz,1000,.75]
assert x[10]==0
print("Het-RZDT2 incremental effect upper bound, share of total gain",x[14]-x[9],(x[14]-x[9])/(x[14]-x[4]))
timings=[parts(r) for r in table("ec_tab_scaling") if parts(r)[0] in ("Dense antichain","Random cloud")]
assert len(timings)==12 and all(float(r[-1])==0 for r in timings)
print("Dense 600 speed ratio",float(timings[5][2])/float(timings[5][3]))
# Blind-file check limited to explicit markers.
keys={k for group in re.findall(r"\\cite\w*\{(.*?)\}",s) for k in group.split(",")}
bib=re.findall(r"\\bibitem\[.*?\]\{(.*?)\}",s)
assert keys==set(bib) and len(keys)==len(bib)==51
mains,ec=s.split(r"\begin{document}")[1:]
labels=lambda v:set(re.findall(r"\\label\{(.*?)\}",v))
refs=lambda v:set(re.findall(r"\\(?:eq)?ref\{(.*?)\}",v))
assert not refs(mains)-labels(mains)-{"ec:"+k for k in labels(ec)}
assert not refs(ec)-labels(mains)-labels(ec)
assert re.findall(r"\\author\{(.*?)\}",s)==["Anonymous Authors"]*2
print("51 citations and labels resolve. Both author fields anonymous.")
try:
    import fitz
except ImportError:
    fitz=None
if fitz:
    for pdf in args.inputs.glob("main*.pdf"):
        with fitz.open(pdf) as doc:
            print("PDF",pdf.name,len(doc),"pages, author:",repr(doc.metadata["author"]),
                  "embedded files:",doc.embfile_names())
            print("Unresolved ?? pages", [i+1 for i,page in enumerate(doc) if "??" in page.get_text()])
if args.pin is None:
    print("Skipped pinned historical comparison. Add --pin to read prior verification summaries.")
    raise SystemExit(0)
def load(name):
    return json.loads((args.pin/(name+".json")).read_bytes())
prod,dev,mech=map(load,pops)
for nm,g in zip(pops,[prod,dev,mech]):
    assert len(g["cells"])==j[nm]["archived_cells_checked"]
    print(nm, g["n_runs"], "old reports, old positives",sum(round(r["b_ge2_positive_rate"]*r["n_runs"]) for r in g["cells"]),
          "old flips",sum(r["sign_flip"] for r in g["contrasts"]),"old stored checks",g["stored_u_beta_checked"])
for r in prod["cells"]:
    p,n,m=r["problem"],r["budget"],r["method"]
    vals=[round(r[field],4 if i==0 else (5 if p==ed else 6)) for i,field in enumerate(
        ["cvr_mean","u_excl_mean","u_cov_mean","redundancy_bonus_mean","redundancy_bonus_max"])]
    assert cells[p,n,m]==vals+[round(100*r["b_ge2_positive_rate"],6)]
    if p==ed and m==primary[1]:
        h=r["hv_mean"]/2.325
        e=(h-r["u_excl_mean"])/3
        eb=(h-r["u_cov_mean"])/3
        assert (round(e/(h+e),4),round(eb/(h+eb),4))==intervals[budgets.index(n)]
for r in prod["contrasts"]:
    observed=pairs[r["problem"],r["budget"],r["comparator"]]
    for v,key in zip(observed,["u_excl_diff","u_excl_holm","u_cov_diff","u_cov_holm"]):
        z=r[key]
        assert v==(round(z,6) if "diff" in key else float(f"{z:.2e}" if z<.0001 else f"{z:.5f}"))
print("Historical production 72 cells, 30 contrasts and 3 beta windows pass.")
for r in load("terminal_selectors")["snapshots"]:
    row=snaps[r["problem"],800,r["fraction"]]
    assert r["n_eligible"]==row[2]
    sel=r["selectors"]
    for a,i in zip(["mean_pareto","l2","w"],[3,8,13]):
        d=sel[a]
        assert row[i:i+4]==[d["size"],round(d["w"],9),d["dominated_eligible"],d["dominated_safer"]]
    if r["problem"]==mg and r["fraction"]==.75:
        diff=sel["w"]["w"]-sel["l2"]["w"]
        print("MG ND upper bound",diff,100*diff/(sel["w"]["w"]-sel["mean_pareto"]["w"]),"%")
print("All historical selector scores, sizes and counts agree. Timing is machine-specific.")

def lower_ratio(num,den):
    X,Y=np.array(num),np.array(den)
    scale=t.ppf(.95,len(X)-1)**2/len(X)
    vx,co,vy=np.cov(X,Y).flat[[0,1,3]]*scale
    a,b,c=Y.mean()**2-vy,X.mean()*Y.mean()-co,X.mean()**2-vx
    assert a>0 and Y.mean()>0
    return 100*np.array([X.mean()/Y.mean(),(b-np.sqrt(b*b-a*c))/a])
def bound(v,side):
    return v.mean()+side*t.ppf(.95,len(v)-1)*v.std(ddof=1)/np.sqrt(len(v))
attrib=load("attribution_mg")
raw={k:np.array(v)*1.e6 for k,v in attrib["levels"][1]["raw"].items()}
gap=raw["leg_226"]-raw["leg_1755"]
for i,(key,row) in enumerate(zip(["leg","pair","locked","neu","w"],old)):
    if i==1:
        x,y=raw["leg_226"]-raw["pair_226"],raw["leg_1755"]
    else:
        x,y=raw[key+"_226"],raw[key+"_1755"]
    out=[x.mean(),y.mean(),(x-y).mean(),bound(x-y,1 if i else -1)]
    if i:
        out.extend(lower_ratio(gap-(x-y),gap))
    assert np.allclose(row,out,atol=.005,rtol=0), (key,row,out)
print("Table 3A, all displayed gains, endpoints and fractions reproduced.")
ranks=load("full_menu_MG_frac1_ranks")
assert [k["action"] for k in ranks["sharp_w"]["top20"]]==[k["action"] for k in ranks["neutral_l2"]["top20"]]
for obj in ["sharp_w","neutral_l2"]:
    z=load("full_menu_MG_frac1_"+obj)["fractions"][0]["levels"][1]
    assert [z[a]["action"] for a in ["heldout_challenger","heldout_single_site"]]==[5266,5265]
    ss=z["heldout"]
    print(obj,"N=800 held-out loss and Fieller LCB (%)",lower_ratio(ss["loss_single_site"],ss["positive_gain"]))
print("Historical comparisons finished. No B1000 raw inference validated.")

if args.oracles:
    import itertools
    import importlib.util
    import sys
    def module(path):
        spec = importlib.util.spec_from_file_location(path.stem,path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[path.stem]=mod
        spec.loader.exec_module(mod)
        return mod
    cov=module(args.pin.parent / "coverage_dp.py")
    leg=module(args.pin.parent.parent / "s_hetmoo_v8" / "pareto_dp_v8.py")
    rng=np.random.default_rng(37713)
    n_tests=n_del=n_mult=0
    def enum(f,p,beta):
        # Exact dyadic grid sums, independent of either DP recurrence.
        order=sorted([i for i in range(len(p)) if p[i]>=1-beta and max(f[i])<1],
                     key=lambda i:f[i,0])
        q=(p-(1-beta))/beta
        scores={}
        for k in range(len(order)+1):
            for path in itertools.combinations(order,k):
                if any(f[i,0]>=f[j,0] or f[i,1]<=f[j,1] for i,j in zip(path,path[1:])):
                    continue
                xs,ys=[sorted({1.,*(f[i,d] for i in path)}) for d in (0,1)]
                w=l=neutral=0.
                for x,x1 in zip(xs,xs[1:]):
                    for y,y1 in zip(ys,ys[1:]):
                        covers=[i for i in path if f[i,0]<=x and f[i,1]<=y]
                        if not covers:
                            continue
                        cell=(x1-x)*(y1-y)
                        w+=cell*max(q[i] for i in covers)
                        neutral+=cell*max(q[i] for i in covers[-2:])
                        l+=cell*(q[covers[0]] if len(covers)==1 else max(p[i] for i in covers[-2:]))
                scores[path]=(w,l,neutral)
        return scores
    cases=[(np.array([[0.,.5],[.5,0.],[0.,0.]]),np.array([.75,.75,.796875]),.25)]
    for trial in range(1200):
        n=trial%10
        f=rng.integers(-4,11,(n,2))/8
        if n>1 and trial%3==0:
            f[1]=f[0]
        b=(.125,.25,.5,1.)[trial//10%4]
        p=rng.choice([0.,1-b,1-b/2,1.],n)
        cases.append((f,p,b))
    for f,p,b in cases:
        vals=enum(f,p,b)
        for k,sol in enumerate((cov.solve_coverage_all_deletions(f,p,b),
                                leg.solve_robust_pareto_all_deletions(f,p,b),
                                cov.solve_neutral_l2(f,p,b))):
            val=max(v[k] for v in vals.values())
            assert val==(sol.lower if k==1 else sol.value)
            assert vals[tuple(sol.indices)][k]==val
            if k==1 and len({v[2] for v in vals.values() if v[1]==val})>1:
                n_mult+=1
            if k==2:
                continue
            for u in range(len(p)):
                assert sol.deletion_values[u]==max(v[k] for path,v in vals.items() if u not in path)
                n_del+=1
        n_tests+=1
    print("Additional dyadic tests",n_tests,"archives,",n_del,"W and L2 deletions,",
          n_mult,"archives with different locked-neutral scores at a legacy tie")

