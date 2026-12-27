"""Read-only audit at 5a19d11. Run python -B FH_HetKG_v4_TierW_Checks.py /path/to/repo.
Dependencies: NumPy and SciPy. No experiments, random draws, external I/O or fits.
The aggregate certificate is not a re-audit of the original HPC JSONL shards.
"""
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.fft import dct
from scipy.special import ndtr, ndtri

if not __debug__:
    raise RuntimeError("Run without -O")
sys.dont_write_bytecode = True
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
proj = root/"s_hetmoo_2026"
sys.path.insert(0, str(proj))
build = proj/"cluster/fh_hetkg_v4_dev_20261227"
batch = root/"workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/hpc_summary"
def read(path):
    return json.loads(path.read_bytes())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
src = {p.relative_to(proj).as_posix(): digest(p) for p in (proj/"s_hetmoo_v4").glob("*.py")}
assert len(src) == 6
manifest = read(build/"SOURCE_MANIFEST_SHA256.json")
assert all(manifest[k] == v for k,v in src.items())
fingerprint = hashlib.sha256(json.dumps(src,sort_keys=True,separators=(",",":")).encode()).hexdigest()
assert fingerprint == "4952013fe14a3a3b7f147f8199fd8ff15dbfd28eced9800fcdfa59dff64a76ff"
assert fingerprint == manifest["v4_source_sha256"]
items = read(build/"manifests/dev_panel_705.json")["items"]
assert len({r["item_key"] for r in items}) == 705
assert Counter(r["seed"] for r in items) == {s:141 for s in range(100,105)}
cert = read(batch/"MERGE_CERT_v4_dev.json")
assert cert["valid"] == cert["expected"] == 1215 and cert["complete"]
assert cert["dev_seeds"] == list(range(100,105))
for tag,n,count in [("v4",705,45),("frozen",510,56)]:
    c = cert[tag]
    assert c["expected"] == c["found"] == c["valid"] == n and c["complete"]
    assert c["valid_receipts"] == c["required_receipts"] == count
print("v4 Python build",fingerprint,"| panel 705 | certified 705+510")

from s_hetmoo_v4 import block_allocation as ba, surrogate_v4 as sg
for module in (ba,sg):
    assert Path(module.__file__).resolve().parent == proj/"s_hetmoo_v4"
for name in ("__init__", "fh_chv_kg"):
    path = Path(sys.modules["s_hetmoo_v3"].__file__).parent/(name+".py")
    assert digest(path) == manifest["s_hetmoo_v3/"+name+".py"]
def table(filename, key):
    with (batch/filename).open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f))
    result = {(r["problem"],int(r["budget"]),r[key]):r for r in rows}
    assert len(rows) == len(result)
    return result
data = table("v4_dev_summary.csv","method")
pair = table("v4_dev_vs_fh_hetkg.csv","comparator")
cells = sorted({(p,b) for p,b,m in data})
methods = set(m for p,b,m in data)
assert (len(cells),len(methods),len(data),len(pair)) == (17,15,243,226)
assert all(int(r["n_seeds"])==5 for r in data.values())
assert all(int(r["n_paired"])==5 for r in pair.values())
full, parent, ed, mg, rz, sk = "FH-HetKG","SHetKG","ED-Staff-24","Microgrid-BESS-24","Het-RZDT2","HD-Skewed-20"
hom,gauss = full+"-Hom",full+"-Gauss"
def get(p,b,m=full,k="hv"):
    return float(data[p,b,m][k+"_mean"])
external = {m for m in methods if m != parent and not m.startswith(full)}
abl = {full+"-"+suffix for suffix in ("Hom","Gauss","FixedStage","Unrep","NoBasis")}
counts, inv = Counter(), Counter()
for (p,b,m),r in pair.items():
    h,c,u = vals = [float(r[k+"_diff"]) for k in ("hv","cvr","u_beta")]
    np.testing.assert_allclose(vals,[get(p,b,full,k)-get(p,b,m,k) for k in ("hv","cvr","u_beta")],atol=1.1e-7)
    if p in (ed,mg):
        if m in (parent,full+"-FixedStage"):
            counts["fail" if u<=0 or c>=0 else "review" if h<0 else "ok"] += 1
        elif b==800 and m in external:
            counts["fail" if h<=0 or u<=0 or c>0 else "ok"] += 1
    if m in abl:
        inv["all"] += 1
        if h<0 and u<0:
            inv[m] += 1
assert counts == {"fail":13,"review":1,"ok":8}
assert inv["all"]==73 and sum(inv.values())-inv["all"]==25
print("G1",dict(counts),"| G3 inversion counts",dict(inv))
g2 = []
for b in (300,500,800):
    h = get(rz,b)
    best = max(get(rz,b,m) for m in ("SAASBO-cMOO",parent,hom))
    g2.append(h>max(.92,best))
    print("G2",b,h,best)
assert g2 == [False,True,True]
for method,wins in [(full,4),(full+"-Ord",2),(full+"-Risk01",2)]:
    ok = [get(p,b,method)>get(p,b,gauss) and get(p,b,method,"cvr")<get(p,b,gauss,"cvr")
          for p,b in cells if p in (ed,mg,sk)]
    assert len(ok)==8 and sum(ok)==wins
    print("Gauss strict wins",method,sum(ok))
assert get(sk,300,gauss,"cvr") == get(sk,300,full,"cvr") == 0
for b in (300,500):
    p = "Homo-Null-20"
    gap,cvr = abs(float(pair[p,b,hom]["hv_diff"])),get(p,b,full,"cvr")
    assert (gap<.01 and cvr<=.01)==(b==500)
    print("null",b,gap,cvr)
def time800(m,k="wall_time_sec"):
    return np.mean([get(p,b,m,k) for p,b in cells if b==800])
t = time800(full)
assert t<150 and time800(parent)/t>=4
print("G4 seconds, speedup, prediction seconds",t,time800(parent)/t,time800(full,"candidate_pred_sec"))
print("ED replacement sensitivity",get(ed,800)+.6747/5, "required",5*(get(ed,800,parent)-get(ed,800)))
print("RZ replacement sensitivity for Hom and .99",.5831+5*(np.array([get(rz,300,hom),.99])-get(rz,300)))
assert get(mg,800,hom,"u_beta") > get(mg,800,full,"u_beta")
assert get(mg,800,hom,"u_beta_certified") < get(mg,800,full,"u_beta_certified")
print("Minimum unpadded post-init repeats conditional on dossier seed counts",
      155-round(5*get(rz,300,full,"padded_ref_steps")),181-round(5*get(ed,800,full,"padded_ref_steps")))

# Direct code probes. A unit isolated rectangle, certain objective, two tail laws.
def data_for(p0,p1,w=.5,eps=0.,j=0.):
    def component(p):
        return np.array([p]),ndtri([p]),np.full((1,1,1),eps**2),np.full((1,1,1),j),np.ones((1,1))
    f = np.zeros((1,2))
    p = np.array([(1-w)*p0+w*p1])
    return (f,f.copy(),np.ones_like(f),p,ndtri(p),*component(p0),*component(p1),np.array([w]))
for p0,p1,eps,j,expected in [(.6,.9,0.,0.,.30),(.55,.95,1e-6,1.,.40)]:
    a = data_for(p0,p1,eps=eps,j=j)
    plan = ba.whole_block_plan(8,a,None,[0])
    print("component-wise mixture plan",plan)
    assert plan.kind=="replicate" and abs(plan.value-expected)<1e-6
    assert abs(max(4*(a[3][0]-.75),0)) < 1e-14

# A pair of fixed objective rectangles, log-probit experiment with unit gradients.
p = np.full(2,.75)
f = np.array([[0.,0.],[.3,0.]])
args = p,ndtri(p),np.ones((2,1,1)),np.array([1/50.,1.]).reshape(2,1,1),np.ones((2,1))
new = (f,np.zeros_like(f),np.ones_like(f),p,ndtri(p),*args,*args,np.zeros(2))
scores = np.array([ba.opening_scores(new,np.empty((0,2)),h) for h in (1,8,700)])
print("screening scores b=1,8,700",scores.tolist())
assert scores.argmax(1).tolist() == [1,1,0]

# A first-draw feasible opening with fixed net value. A dyadic endpoint changes the action.
def tax(blocks):
    b = np.asarray(blocks)
    K = ba.option_value(1.,ndtri(.75),np.sqrt(b/(b+50.)))
    E = np.where(b>0,.02,0.)
    return K[-1]-K[-2],ba.block_decision(K[None,:],E[None,:],b,127)
coarse,dense = tax(ba.block_grid(127)), tax(np.arange(128))
print("grid opportunity costs and choices",coarse,dense)
assert coarse[0]>.02>dense[0] and coarse[1].kind=="replicate" and dense[1].kind=="open"

# Fixed component, no mean uncertainty, only log scale would convey information.
V,J = np.diag([0.,.5])[None,:,:],np.diag([1.,.5])[None,:,:]
rho = ba.resolution(V,J,np.array([[1.,.7]]),[1])[0,0]
val = ba.option_value(1.,ndtri(.75),rho)
print("credited scale-only resolution and gain",rho,val)
assert abs(rho-np.sqrt(.2))<1e-10 and val>.23

# Event-only Gaussian integration conditional on fixed log scale and slope.
m = sg.ConstraintModel()
r,h = 1.7,.5625
m.theta = np.array([0.,0.,2*np.log(r)])
m.cov = np.eye(3)
m.before_k = 0
m.prior = [tuple(np.array([u]) for u in (m.za,h,0.,0.))]
old = m.theta[-1]
m._update_tilt(np.array([[.65]]),1.)
D = 1+r*r*h
true_derivative = -m.za*r*r*h/(2*D**1.5)
u = lambda k: m.za/np.sqrt(1+np.exp(k)*h)
fd = (u(old+1e-5)-u(old-1e-5))/2e-5
assert m.theta[-1]==old and abs(fd-true_derivative)<1e-8
print("tilt event v4, integrated, kappa derivative",ndtr(m.za/np.sqrt(1+h)),ndtr(u(old)),fd)
zstar = 1+np.log(.05)
cut = m.za-.525/.85
print("Skewed physical z and illustrative tilted base cutoff",zstar,cut,ndtr(m.za+.525+.85*(zstar-m.za)))
q = dct(np.eye(30),axis=0,norm="ortho")
coef = np.array([6.8,9.6,8.8])@q[[1,3,6]]/np.sqrt(15)
print("Spectral log variance half-range",.5*np.abs(coef).sum())
assert .5*np.abs(coef).sum()>8.4
# Finite verification of proposed subproblems. These are mathematical checks, not v5 performance tests.
from itertools import product
# Portfolio, 3 distinct job curves. Confirm dense recurrence and dual bound by full enumeration.
horizon = 4
G = np.array([[0.,.03,.12,.15,.18],[0.,.08,.10,.13,.16],[0.,.01,.05,.16,.17]])
blocks = np.arange(horizon+1)
F,_ = ba.knapsack(G,blocks,horizon)
exact = max(sum(row[b] for row,b in zip(G,plan)) for plan in product(blocks,repeat=len(G))
            if sum(plan)<=horizon)
slopes = [0.]+[(row[j]-row[i])/(j-i) for row in G for j in blocks for i in range(j)]
bound = min(x*horizon+np.max(G-x*blocks,axis=1).sum() for x in slopes if x>=0)
assert abs(exact-F[-1,-1])<1e-12 and -1e-13<=bound-exact<=np.ptp(G,axis=1).max()+1e-12
print("A integer optimum and dual bound",exact,bound)
# In B's local tree, a first draw identifies whether a second earns 1 (probability 1/2).
# No gain if stopping after just one. Fixed two-call rate .25, adaptive rate 1/3.
def forced_first(lam):
    return -lam + .5*max(0.,1.-lam)+.5*max(0.,-lam)
assert abs(forced_first(1/3))<1e-12 and forced_first(.25)>0
print("B fixed versus contingent opportunity rate",.25,1/3)

# Dependent Bernoulli states and true utility, comparing all paths to the two-cover result.
y = np.array([[.1,.8],[.3,.6],[.5,.35],[.8,.15]])
states = np.array([[1,1,1,1],[1,0,1,0],[0,1,0,1],[0,0,0,0]],dtype=bool)
mass = np.array([.72,.1,.13,.05])
probs = mass@states
bad = ((~states).T*mass)@(~states)
front = ba.select_two_cover_frontier(y,probs,bad)
def expected_utility(ids):
    return sum(t*ba.realized_utility(y[ids],s[ids]) for t,s in zip(mass,states))
best = max(expected_utility(np.flatnonzero(bits)) for bits in product((0,1),repeat=len(y)))
got = expected_utility(front.indices)
assert front.lower<=got+1e-12 and got<=best+1e-12 and best<=front.upper+1e-12
print("T2 lower, returned, optimum, upper",front.lower,got,best,front.upper)
print("All audit assertions passed. Defects reproduced, no optimizer run.")
