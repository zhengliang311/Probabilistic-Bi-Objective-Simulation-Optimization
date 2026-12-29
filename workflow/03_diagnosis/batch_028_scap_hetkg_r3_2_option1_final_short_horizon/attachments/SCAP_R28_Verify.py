"""Read-only Round 28 closure checks. No solver import, runs, credentials or network access.
Use Python 3.10+ on a checkout of 371091335847b6dd5900c3b22a732e829369186b.
    python SCAP_R28_Verify.py /path/to/checkout
A partial export with the published report and c64 also supports table-only checks.
"""
import ast
import json
import math
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean
if not __debug__:
    raise RuntimeError("Enable Python assertions.")
root = Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
db = root/"workflow/03_diagnosis"
base = db/"batch_028_scap_hetkg_r3_2_option1_final_short_horizon"/"exp_option1"
prior = next(db.glob("batch_025*/exp_dp_r2_refinement/dp4c_64anti_results.json"))
manifest = "fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b"
runner = "b15a67cea54cad4157879e5f1171d76bfee74e5baffbea34bf4cde5e76f82981"
cells = ("Microgrid","RZDT2","Nonlin","Spectral","Null","ED")
budgets = (800,300,500,500,800,300)
seeds = range(100,105)
keys = {(i,m,s) for m,ids in (("Full",range(6)),("NoCross",(0,2,3)),("NoSplit",(2,3))) for i in ids for s in seeds}
def index(rows):
    d = {(r["cell"],r["mode"],r["seed"]):r for r in rows}
    assert len(rows)==55 and set(d)==keys
    return d
def eq(x,y):
    assert math.isclose(x,y,abs_tol=1.e-12,rel_tol=0), (x,y)
def digest(b):
    return sha256(b).hexdigest()
for name,h in (("run_r28_option1.py",runner),("R28_Option1.py","618f37d58e9e628533ec8241ffa61216641ce981e550bc7edbb9d591c54db789")):
    assert digest((base/name).read_bytes())==h, "Use original checkout bytes for "+name
c64=index(json.loads(prior.read_bytes())["runs"])
report=(base/"r28_option1_report.md").read_text(encoding="utf8")
outcomes, decisions={},{}
for line in report.splitlines():
    if not line.startswith("| "):continue
    a=[x.strip() for x in line.strip("|").split("|")]
    if a[0] not in cells or a[1] not in ("Full","NoCross","NoSplit"):continue
    if not a[2].isdigit():continue
    k=(cells.index(a[0]),a[1],int(a[2]))
    if len(a)==14:
        assert k not in outcomes
        outcomes[k]=dict(u_cov=float(a[3]),hv_disp=float(a[4]),arch=None if a[5]=="—" else float(a[5]),
                         cvr=float(a[6]),pos_hv=int(a[7]),size=int(a[8]),splits=ast.literal_eval(a[9]),
                         unique=int(a[10]),repeat_calls=int(a[11]),fresh_pairs=int(a[12]))
    if len(a)==19:
        assert k not in decisions
        decisions[k]=list(map(int,a[3:]))
assert set(outcomes)==set(decisions)==keys
for k,v in decisions.items():
    n,fb,prices,nom,novel,chosen,flips,access,menus,wins,d1,d2,f1,f2,p1,p2=v
    assert n==d1+d2==f1+f2+p1+p2 and wins<=menus<=access and flips<=novel<=nom
    assert outcomes[k]["repeat_calls"]==p1+2*p2 and outcomes[k]["fresh_pairs"]==f2
    expected=budgets[k[0]]
    fixed=30+2*(math.isqrt(expected-2)-5)
    assert fixed+f1+2*f2+p1+2*p2==expected
    outcomes[k]["blocks"]=dict(open1=f1,open2=f2,repeat1=p1,repeat2=p2)
def rows(d,i,m="Full"):
    return [d[i,m,s] for s in seeds]
def stat(x):
    return dict(mean=mean(x),min_loso=min(mean(x[:i]+x[i+1:]) for i in range(5)),
                max_loso=max(mean(x[:i]+x[i+1:]) for i in range(5)),effects=x)
def contrasts(d,mode,ids):
    x=[[d[i,"Full",s]["u_cov"]-d[i,mode,s]["u_cov"] for i in ids] for s in seeds]
    return dict(**stat(list(map(mean,x))),positive_cells_by_seed=sum(v>0 for z in x for v in z))
def summarize(d):
    t=[]
    for i in range(6):
        rs=rows(d,i)
        t.append(dict(U=mean(y["u_cov"] for y in rs),HV=mean(y["hv_disp"] for y in rs),
                      Arch=None if i in (0,5) else mean(y["arch"] for y in rs),CVR=mean(y["cvr"] for y in rs),
                      positive=sum(y["pos_hv"] for y in rs),G=sum(y["splits"][2] for y in rs)))
    n=rows(d,2)
    return dict(cells=dict(zip(cells,t)),mean_U=mean(x["U"] for x in t),
        DX=contrasts(d,"NoCross",[0,2,3]),DP=contrasts(d,"NoSplit",[2,3]),
        NL_Arch=stat([r["arch"] for r in n]),
        NL_no_split_Arch=mean(r["arch"] for r in rows(d,2,"NoSplit")),
        NL_blocks={k:sum(r["blocks"].get(k,0) for r in n) for k in ("open1","open2","repeat1","repeat2")})
z=summarize(outcomes)
w=summarize(c64)
eq(z["DX"]["mean"],.021520425388082073)
eq(z["DX"]["min_loso"],.01395717445469176)
eq(z["DP"]["mean"],-.00022894388955365663)
eq(z["DP"]["min_loso"],-.0008202933764792919)
assert z["NL_Arch"]["max_loso"]<.98
assert sum(decisions[2,"Full",s][9] for s in seeds)==948
eq(w["DX"]["mean"],.029332615750412485)
print(json.dumps(dict(R28=z,c64=w),indent=2))
raw=base/"r28_option1_results.json"
if not raw.is_file():
    print("Published tables only. Raw action tests skipped because the ledger is absent.")
    sys.exit(0)
b=raw.read_bytes().rstrip(b"\r\n")+b"\r\n"
assert len(b)==12047732 and digest(b)=="9fe11628537b1b6dfceb65b99ba269d327ff42e70b0c87355674243d48b88b58"
data=json.loads(b)
assert data["complete"] and data["stage1_passed"] and data["stage2_passed"] and not data["stage3_passed"]
assert data["manifest_sha256"]==manifest and data["total_loc"]==1096 and data["environment"]["runner_sha256"]==runner
all_rows=index(data["runs"])
checks=Counter()
for key,r in all_rows.items():
    i,mode,s=key
    assert r["environment"]==data["environment"] and r["manifest_sha256"]==manifest
    assert digest(json.dumps(r["action_path"],separators=(",",":")).encode("ascii"))==r["action_seq_sha256"]
    assert r["budget"]==budgets[i]
    for k,v in outcomes[key].items():
        if k=="blocks":continue
        if type(v) is float:eq(v,r[k])
        else:assert r[k]==v
    menus={q["step"]:q for q in r["menus"]}
    assert len(menus)==r["decisions"]==len(r["menus"])
    t=0
    seen=set()
    for x,cost in r["action_path"]:
        checks["blocks"]+=1
        q=menus.pop(t,None)
        if q is not None:
            entries=q["entries"]
            checks["menus"]+=1
            checks["prices"]+=len(entries)
            assert entries[q["chosen"]][:3]==[x,cost,tuple(x) in seen]
            def winner(ids):
                j=max(ids,key=lambda k:entries[k][4])
                return j if entries[j][4]>=1e-12 else q["greedy"]
            ids=range(len(entries))
            assert winner(ids)==q["chosen"]
            assert winner(j for j in ids if not q["novel"] or j!=q["paid_label"])==q["without_label"]
            assert q["flip"]==(q["chosen"]!=q["without_label"])
            for j,(site,a,paid,k,price) in enumerate(entries):
                assert paid==(tuple(site) in seen) and math.isfinite(price) and k*a<=q["H"]
                if j in q["pos_access"]:
                    assert not paid and k==1 and q["H"]>=2*a
                else:assert k==min(2,q["H"]//a)
            if i==2 and mode=="Full" and q["chosen"] in q["pos_access"]:checks["NL_shortened_cost_"+str(cost)]+=1
        seen.add(tuple(x))
        t+=cost
    assert t==r["budget"] and not menus and len(seen)==r["unique"]
    checks["budget"]+=t
    if mode=="NoCross":
        assert r["cross"]==r["nonzero_drift"]==r["max_other_variance_l1"]==0
        assert r["pair_checks"]==r["chosen_paid2"]+r["chosen_fresh2"]
        checks["no_cross"]+=r["pair_checks"]
    if mode=="NoSplit":
        assert sum(r["splits"])==0 and r["slope_counts"]==[4,4,4]
        full=all_rows[i,"Full",s]
        if not any(full["splits"]):
            assert full["action_path"]==r["action_path"] and full["u_cov"]==r["u_cov"]
            checks["inactive"]+=1
    if "coverage_loss" in r:
        h=r["coverage_loss"]
        eq(h["H_S"],r["hv_raw"]/h["reference_hv"])
        eq(h["H_D"]*h["reference_hv"],r["arch"]*r["gate_a_divisor"])
        eq(1-h["H_S"],h["discovery_loss"]+h["eligibility_loss"]+h["selection_loss"])
        checks["synthetic"]+=1
assert checks==dict(blocks=21480,menus=19515,prices=89267,budget=30000,no_cross=2264,inactive=7,synthetic=40,
                    NL_shortened_cost_1=927,NL_shortened_cost_2=21)
g=z["cells"]
gates=[g["ED"]["U"]>=.17 and g["ED"]["positive"]==5,
       g["RZDT2"]["HV"]>=.96 and sum(r["dual"] for r in rows(all_rows,1))>=4,
       g["Microgrid"]["U"]>0 and g["Microgrid"]["positive"]>=4 and g["Microgrid"]["CVR"]<=.25,
       g["Nonlin"]["Arch"]>=.98 and g["Nonlin"]["CVR"]<=.10,
       g["Spectral"]["Arch"]>=.955 and g["Spectral"]["CVR"]<=.10,
       g["Null"]["CVR"]<=.10 and all(not any(r["splits"]) for r in rows(all_rows,4))]
assert gates==[True,True,True,False,True,True] and g["Nonlin"]["G"]+g["Spectral"]["G"]>=1
print("Verified",dict(checks),"5/6 with negative D_P. Binding STOP.")
