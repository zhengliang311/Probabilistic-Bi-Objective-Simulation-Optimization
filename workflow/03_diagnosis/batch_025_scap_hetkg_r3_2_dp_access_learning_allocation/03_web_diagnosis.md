05_plan_fidelity_and_integrity_audit(20261229-204204).md文档exp_dp_report.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: fd00c45eb2d2fe981772808fa677ccf02fa0206d | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/fd00c45eb2d2fe981772808fa677ccf02fa0206d]

Reusing our bound thread `or-hetmoo-code-gpt` for **SCAP-HetKG Round 25 Exact Coverage-DP Access/Learning & Direct DP-KG Review** (`530` local zero-lease dev runs, `0` Slurm runs, `0` bytes diff on `s_hetmoo_scap/` from `042b1ef`, confirmation seeds `300..319` 100% sealed).

**Repository & Pushed Commit**:
- Repo: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
- Pushed HEAD: `fd00c45` (pinned solver `042b1ef` untouched; all Round 25 harnesses, reports, and JSONs committed under `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/`).

**Attached**:
1. `05_plan_fidelity_and_integrity_audit.md` — Master 530-run dossier (`DP4`, `DP4c_Union_K2`, `DP4c_K2_64Anti`, `DP4j_SplitNom_64Anti`, `NoCross`, `NoSplit`, drift root-cause on `ED s104` at call 110 axis `18 -> 24`, and exact `RZDT2 s104` autopsy).
2. `exp_dp_report.md` — Full 12-state exact correlated DP-KG oracle table (772 actions, `0.0` DP error across 3,392 draws), `F2` second-single commitment audit (`1/23 = 4.35%`), duplication-invariance (`<= 3.33e-16`), and convex gap (`-6.51e-19` across 54,497 plans).

**Major Breakthroughs Achieved (Zero Cheating, Zero Scale Constants, `<= 1,099` Core LOC, `~33s` Mean Wall Time)**:
1. Following `SCAP_R3_2_Review.md` §8, we replaced heuristic ownership + arbitrary scale constants with **exact overlap-free cellwise revelation weights** `revelation()` (`DP1_union` cut 12-state oracle regret by 2.5x to `0.00236`) + **vectorized value-only exact strict-antichain `inside()` DP** (`0.0` error) + **every-step 5-action per-call 2-block antithetic DP-KG** (`k = min(2, H//r)`).
2. **THREE clean variants broke through to `5/6` Gate A** (fixed-action `NoCrossSiteVar` invariance PASS, all 3 split channels retained, exact `0.75` cutoff):
   - **`DP4c_Union_K2`** (`1,099` LOC, `32` anti): **PASS** on `Microgrid (4/5, +.0079, CVR .20)`, `RZDT2 (.9692, 5/5 dual, CVR .000)`, `ED (5/5, +.1880, CVR .033)`, `Spectral (+.5200, .9672)`, `Null (+.5291, CVR .000, 0 spl)`; missed `Nonlin` by **`0.00042`** (`Arch .97958` vs `.980`). `D_X = +.0119 (min LOSO +.0091)`, `D_P = +.0012`.
   - **`DP4c_K2_64Anti`** (`1,099` LOC, `64` anti, horizon-feasible `k = min(2, H//r)`): **PASS** on `Microgrid (5/5, +.0111, CVR .0000!!)`, `ED (5/5, +.1725, CVR .0000!!)`, `Null (5/5, +.5320, CVR .0000, 0 spl!!)`, `Nonlin (Arch .98628 > .985 stretch!!, +.5945, 3 G-splits)`, `Spectral (+.5190, .9677, CVR .0029, 5 G-splits)` — AND **simultaneously clears BOTH Gate C hostile-referee causal hurdles**: **3-cell `Full - NoCross = +0.02933 (min LOSO = +0.02487)`** AND **2-cell `Full - NoSplit = +0.00358 (min LOSO = +0.00141, 8 G-splits across 7/10 HD runs!)`**! Missed ONLY `RZDT2` (`Arch .9828 -> Rep .8533, 4/5 dual`).
   - **`DP4j_SplitNom_64Anti`** (`64` anti, split paid/all nomination): **PASS** on the exact same 5/6 (`ED +.2041 5/5 CVR .0000`, `Nonlin +.6093 .9829`, `Spectral +.5205 .9694`, `Microgrid 4/5 .200`, `Null`), with **`D_X = +.0247 (min LOSO +.0128)`** and **`D_P = +.01321 (min LOSO +.00223)`**! Missed ONLY `RZDT2` (`Arch .9846 -> Rep .8497, 4/5 dual`, fixing `s104 -> .9610` while `s101 -> .5759`).
3. **Exact Root Cause of the Single Remaining `RZDT2` Seed Cliff**: When a quiet island (`x_1 < 0.5`) is unsplit (`splits=[0,0,0]`), `id=35` (`0/19` violations!) sits at `p = 0.24` under pooled shrinkage, so `KG_2(left) = 0` while right-island polishing has `KG_2(right) = 0.002 > 0`, starving Island 1 of fresh pairs under every-step (`interval = 1`) `KG_2`.

Please reply in **English** with an independent AE audit (ideally verified on **Linux Python 3.12 / NumPy 2.3.5 / SciPy 1.17.0**, matching our Slurm nodes!):
1. Verify `revelation()`, `inside()`, and `DP4c_Union_K2` / `DP4c_K2_64Anti` / `DP4j_SplitNom_64Anti` mathematically & empirically (and assess whether `DP4c_K2_64Anti` or `DP4c_Union_K2` already passes `6/6` or `5/6` on Linux!).
2. Propose and test **>= 2 clean, principled, zero-cheating unifications (`<= 1,100` core LOC)** to eliminate the 1-seed unsplit-island starvation on `RZDT2` while preserving ALL FIVE breakthroughs of `DP4c_K2_64Anti` (e.g., `kg_compare_interval = 2` interleaving convex multi-step `Plan.greedy(H)` with direct `DP-KG`, decoupled RNG streams, or horizon-bridged lookahead / variance-aware nomination).
3. If a clean `<= 1,100`-LOC unified design passes **ALL 6/6 Gate A cells + `D_X > 0 (min LOSO > 0)` + `D_P > 0 (min LOSO > 0)` + `>= 1` HD G-split + `0` Null splits** cleanly on Linux, please attach **`SCAP_R3_2.patch`** against `042b1ef` + deterministic checks + updated Theorems 1–4 / `inside()` / `revelation()` proof obligations so we can run full local `pytest -W error` + Lean 4.37.1 + independent `read-only` Codex audit and immediately launch certified **Linux Slurm Gate A**!

# Round 25 — Independent AE ruling

**Decision: HOLD Linux Slurm Gate A. Retain DP4c_K2_64Anti as the reference architecture.**

I independently audited the 530 committed runs, executed **155 additional Linux development trajectories**, tested eight allocation variants, and expanded the exact DP verification to 98,816 action–draw comparisons.

The computational breakthrough survives independent verification. The remaining problem is more fundamental than a single unlucky seed.

## Deliverables

- SCAP_Round25_Review.md — Full AE report, mathematical diagnosis, Linux scorecards and architectural recommendations.
- SCAP_R25_Proof_Obligations.md — Revised Theorems 1–4 obligations, DP recurrence proof, revelation bounds and counterexamples.
- SCAP_Round25_Evidence.zip — Reproduction scripts, 155 Linux result rows, deterministic checks, experimental policies, forensic traces and checksums.

All experiments used development seeds 100–104. Confirmation remained sealed. No Slurm jobs or repository modifications were made.

---

## 1. Independent Linux verification

The execution environment matched your requested package versions.

| Component | Verified environment |
| --- | --- |
| OS | Linux x86-64 |
| Python | 3.12.16 |
| NumPy | 2.3.5 |
| SciPy | 1.17.0 |
| OpenBLAS | 0.3.30, single-threaded |

### Gate A replication

| Cell | DP4c 32 anti | DP4c 64 anti |
| --- | --- | --- |
| Microgrid 800 | PASS · .007892 | PASS · .010940 |
| RZDT2 300 reported HVr | PASS · .969245 | **FAIL · .852076** |
| Nonlin 500 archive HVr | **FAIL · .979109** | PASS · .986307 |
| Spectral 500 utility | PASS · .520640 | PASS · .518248 |
| Null 800 utility | PASS · .530155 | PASS · .528686 |
| ED 300 utility | PASS · .177823 | PASS · .172490 |
| **Overall** | **5/6** | **5/6** |

Linux does not eliminate either failure.

DP4j_SplitNom_64Anti independently reproduced RZDT2 at .849735. Its generated core also measures **1,102 physical LOC**, exceeding the stated limit. I stopped its Linux replay after that decisive failure.

### Matched Linux causal contrasts

| Contrast | Mean | Minimum LOSO |
| --- | --- | --- |
| Full − NoCross | **+.028406** | **+.023710** |
| Full − NoSplit | **+.002630** | **+.000218** |

Both pooled criteria pass. All 2,318 recorded NoCross pair checks exhibited zero off-site variance drift.

There is nevertheless an important distinction in evidentiary strength. **Seed 104 contributes 93.36% of the Linux partition premium.** Both individual HD cells have negative worst deletion folds for NoSplit.

The cross-site variance contribution is considerably more convincing than the incremental partition contribution.

## 2. Mathematical audit

### inside() — PASS

The maximum-density pivot recurrence is correct for the frozen strict-antichain reporting problem.

- All 772 actions at both evaluated depths and 64 draws yielded **zero discrepancy** across 98,816 comparisons.
- Independent exhaustive enumeration on 672 additional draws produced maximum error $2.78\times10^{-16}$.

### revelation() — PASS with a necessary theorem qualification

The elementary-cell allocation is exact for its frozen-witness revelation contest. Its aggregate satisfies

$$
0\leq \sum_i\widetilde I_i
\leq \left|\bigcup_i R_i\right|-V(S,p).
$$

However, its interpretation as exact reoptimized information value or a general upper bound on expected decision loss is invalid.

The proof supplement gives explicit counterexamples. One produces expected missed feasible coverage of .796875 against revelation mass .75.

**Preserve the convex allocation certificate, but revise the expected-loss interpretation.** The certificate applies to the frozen pre-KG allocation objective. It does not establish optimality of the subsequently exchanged action.

I also identified an endgame defect in the original 32-draw generator. Twelve of 44 deterministic comparison fixtures priced infeasible lookahead lengths. The 64-draw implementation correctly handles this.

## 3. The RZDT2 diagnosis changes materially

Three findings overturn the single-seed explanation.

**First, the left island is noisier.** The actual constraint generator gives

$$
\sigma_G(u)=.015\exp\{2(1-u_1)+.5u_3\}.
$$

The left-to-right endpoint variance ratio is $e^4=54.598$, holding $u_3$ fixed.

**Second, rescuing seed 104 alone is mathematically insufficient.** Even replacing its Linux reported HVr with 1.000 raises the five-seed mean only to **.934622**, below .960.

**Third, the largest failure occurs before direct KG valuation.**

Across the three weak histories, the same efficient paid design appeared on **341 of 341 late slates and entered zero direct comparison menus**.

The frozen post-run diagnostic is particularly revealing.

| Seed | Actual HVr | HVr after perfect information at that design |
| --- | --- | --- |
| 100 | .858592 | .986287 |
| 102 | .896359 | .970251 |
| 104 | .587270 | .987519 |

These interventions would raise the five-seed mean to .972444. They are retrospective diagnostics using perfect information, with no oracle input supplied to any tested policy.

For seed 104, fixing your identified site 35 alone reaches just .699340. Its objective geometry limits its contribution.

The architectural target is therefore **nomination of useful paid alternatives followed by sufficient valuation depth**.

## 4. Eight clean architectural tests

All eight experimental variants remained within 1,100 core physical LOC and passed the fixed-action NoCross assay.

| Architecture | LOC | RZDT2 reported HVr | Dual |
| --- | --- | --- | --- |
| Original c64 | 1,099 | .852076 | 4/5 |
| Comparison interval two | 1,097 | .885919 | 4/5 |
| Separate RNG streams | 1,098 | .858851 | 4/5 |
| Funded multiplicity | 1,097 | .803495 | 3/5 |
| Leader horizon bridge | 1,100 | .933526 | 5/5 |
| Horizon-feasible 32 | 1,097 | .969245 | 5/5 |
| Paid challenger 32 | 1,100 | .963631 | 5/5 |
| Paid challenger 64 | 1,100 | .950069 | 5/5 |
| **Upside endpoint 64** | **1,100** | **.973784** | **5/5** |

### Most promising new formulation

For each unselected paid site, calculate

$$
B_i=V(P,p^{i=1})-V(P,p).
$$

Its exact frozen one-label information value is $p_iB_i$. The experimental upside rule nominates the maximum $B_i$, retaining probabilistic valuation through the KG experiment.

Price its pair at the feasible horizon endpoint,

$$
k=\lfloor H/2\rfloor,\qquad
G_i=\frac{\mathbb E[V_i^{(k)}]-V_0}{2k}.
$$

Execute one block and replan.

This produced a genuine recovery.

| Cell | Linux result | Verdict |
| --- | --- | --- |
| RZDT2 | .973784, 5/5 dual | PASS |
| Nonlin | Arch .986813, U .609966 | PASS |
| ED | U .142874, 4/5 positive | **FAIL** |

RZDT2 seed 104 recovered to .989276 with **zero splits**. ED seed 102 returned an empty report. Further screening stopped at this decisive failure.

## 5. Recommended Round 26 direction

I recommend one prespecified experiment involving **equal-budget continuation comparison**.

Compare the ordinary short-KG leader $a$ and the upside challenger $b$ using the same greedy completion rule after each proposed first action,

$$
n_h=e_h+\pi_h(H-r_h),\qquad h\in\{a,b\}.
$$

Evaluate both completed allocations using common Gaussian draws and the exact value DP. Execute the first block of the preferred completion.

This directly incorporates the opportunity cost that appears to have damaged ED while retaining a route to longer-horizon certification. The formulation and falsification protocol are specified in the report. This particular continuation design remains untested.

---

**Release decision:** No SCAP_R3_2.patch is attached because no tested architecture satisfied your complete conjunctive release criterion. The original Lean source hash and 16 theorem targets were verified, but I did not rerun the Lean kernel or complete pytest suite.

The strongest scientific result from Round 25 is the independently reproduced cross-site variance benefit combined with exact decision-value computation. The remaining research question is how to allocate that information acquisition budget without sacrificing discovery or report reliability.

SCAP_Round25_Review.mdSCAP_R25_Proof_Obligations.mdSCAP_Round25_Evidence.zip

ChatGPT 可能会出错。请核查重要信息。
